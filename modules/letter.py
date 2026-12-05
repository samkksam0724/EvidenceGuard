import re
from datetime import date
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

REQUESTABLE_STATUSES = {
    "Conflicting",
    "Insufficient Evidence",
    "Unreadable",
}

DEFAULT_ADDRESSEE = "The Implementing Agency"
REPLY_WITHIN_DAYS = 15

KNOWN_CHECK_TYPES = {
    "project_id_consistency",
    "cross_document",
    "location_consistency",
    "missing_field",
    "date_validity",
    "date_consistency",
    "logical_date_order",
    "internal_arithmetic",
    "duplicate_bill",
}

READABLE_FIELDS = {
    "project_id": "Project ID",
    "sanctioned_amount": "Sanctioned amount",
    "expenditure_amount": "Expenditure amount",
    "location": "Location",
    "sanction_date": "Sanction date",
    "completion_date": "Completion date",
    "bill_date": "Bill date",
    "statement_date": "Statement date",
    "date_order": "Date order",
    "expenditure_breakdown": "Expenditure breakdown",
    "bill_number": "Bill number",
    "sanction_order_document": "Sanction order document",
    "expenditure_statement_document": "Expenditure statement document",
    "bill_document": "Bill document",
    "completion_report_document": "Completion report document",
}

DATE_DOCUMENT_NAMES = {
    "sanction_date": "sanction order",
    "completion_date": "completion report",
    "bill_date": "bill",
    "statement_date": "expenditure statement",
}

MONEY_FIELDS = {
    "sanctioned_amount",
    "expenditure_amount",
    "material_cost",
    "labour_cost",
    "other_cost",
    "expenditure_breakdown",
}


def _readable_field(field):
    if not field:
        return "Field"
    key = str(field).strip()
    if key in READABLE_FIELDS:
        return READABLE_FIELDS[key]
    return key.replace("_", " ").capitalize()


def _humanize_explanation(explanation):
    """Replace known snake_case field names in explanation text with readable names."""
    text = str(explanation or "")
    for key in sorted(READABLE_FIELDS, key=len, reverse=True):
        label = "project ID" if key == "project_id" else READABLE_FIELDS[key].lower()
        pattern = rf"(?<![.\w]){re.escape(key)}(?![.\w])"
        text = re.sub(pattern, label, text)
    return text


def _parse_money_number(raw):
    if isinstance(raw, bool):
        return None
    if isinstance(raw, (int, float)):
        return float(raw)
    if isinstance(raw, str):
        cleaned = re.sub(r"^(?:rs\.?|inr)\s*", "", raw.strip(), flags=re.IGNORECASE)
        cleaned = cleaned.replace(",", "").strip()
        if not cleaned:
            return None
        try:
            return float(cleaned)
        except ValueError:
            return None
    return None


def _format_money_number(num):
    if num.is_integer():
        return f"Rs. {int(num):,}"
    return f"Rs. {num:,.2f}"


def _format_amount(value):
    if value in (None, "", 0):
        return None
    num = _parse_money_number(value)
    if num is not None:
        if num == 0:
            return None
        return _format_money_number(num)
    return f"Rs. {value}"


def _format_money_value(value, normalized_value=None):
    if value is None or value == "":
        return "not found"
    if isinstance(value, dict):
        if not value:
            return "not found"
        parts = []
        for k, v in value.items():
            key_label = _readable_field(k).lower() if str(k) in READABLE_FIELDS else str(k)
            parts.append(f"{key_label}: {_format_money_value(v)}")
        return ", ".join(parts)
    num = _parse_money_number(value)
    if num is None and normalized_value is not None:
        num = _parse_money_number(normalized_value)
    if num is not None:
        return _format_money_number(num)
    return str(value)


def _format_source_value(value, field=None, normalized_value=None):
    if value is None or value == "":
        return "not found"
    if field in MONEY_FIELDS or (isinstance(field, str) and (field.endswith("_amount") or field.endswith("_cost"))):
        return _format_money_value(value, normalized_value)
    if isinstance(value, dict):
        if not value:
            return "not found"
        return ", ".join(f"{k}: {v}" for k, v in value.items())
    return str(value)


def _describe_sources(sources, status, field=None):
    if not isinstance(sources, (list, tuple)) or not sources:
        return ""
    parts = []
    for source in sources:
        try:
            if not isinstance(source, dict):
                parts.append(str(source))
                continue
            where = str(source.get("source_file") or "unknown document")
            page = source.get("page")
            if page is not None:
                where += f" (page {page})"
            val_text = _format_source_value(
                source.get("value"),
                field=field,
                normalized_value=source.get("normalized_value"),
            )
            parts.append(f"{where}: {val_text}")
        except Exception:
            parts.append(str(source))

    if not parts:
        return ""
    if status == "Conflicting" and len(parts) >= 2:
        return "Disagreeing sources and values: " + "; ".join(parts)
    return "Sources checked: " + "; ".join(parts)


def _non_csv_sources(finding):
    names = []
    for key in ("unreliable_sources",):
        raw = finding.get(key)
        if isinstance(raw, (list, tuple)):
            for item in raw:
                text = str(item).strip()
                if text and text not in names:
                    names.append(text)
    if names:
        return names

    sources = finding.get("sources")
    if isinstance(sources, (list, tuple)):
        for source in sources:
            if isinstance(source, dict):
                name = str(source.get("source_file") or "").strip()
                if name and name != "project_records.csv" and name not in names:
                    names.append(name)
    return names


def _build_agency_request(finding, field_label, formatted_diff):
    """Build agency-addressed request text for known check types, else use suggested_evidence."""
    check_type = finding.get("check_type")
    field = str(finding.get("field") or "")
    status = str(finding.get("reliability_status") or "")
    fallback = str(finding.get("suggested_evidence") or "").strip()

    if check_type not in KNOWN_CHECK_TYPES:
        return fallback, False

    field_lower = field_label.lower()

    if status == "Unreadable":
        files = _non_csv_sources(finding)
        file_desc = ", ".join(files) if files else "the supporting document"
        return (
            f"Please send a clearer or digital copy of {file_desc} "
            f"so that the {field_lower} can be read reliably.",
            False,
        )

    if status == "Conflicting":
        if check_type == "cross_document" and field == "expenditure_amount":
            if formatted_diff:
                return (
                    "Please send the original bill and expenditure statement, "
                    f"and explain the difference of {formatted_diff}.",
                    True,
                )
            return (
                "Please send the original bill and expenditure statement, "
                "and explain the difference.",
                False,
            )

        if check_type == "cross_document" and field == "sanctioned_amount":
            if formatted_diff:
                return (
                    "Please send the original sanction order and confirm the "
                    f"sanctioned amount (difference of {formatted_diff}).",
                    True,
                )
            return (
                "Please send the original sanction order and confirm the "
                "sanctioned amount.",
                False,
            )

        if check_type == "date_consistency":
            doc_name = DATE_DOCUMENT_NAMES.get(field, "supporting document")
            return (
                f"Please send the original {doc_name} to confirm the {field_lower}.",
                False,
            )

        if check_type == "project_id_consistency":
            return (
                "Please send the original documents and confirm the correct Project ID.",
                False,
            )

        if check_type == "location_consistency":
            return (
                "Please send supporting records confirming the project location.",
                False,
            )

        if check_type == "logical_date_order":
            return (
                "Please clarify the sequence of project dates (sanction, bill, "
                "and completion dates) and send copies of the dated records.",
                False,
            )

        if check_type == "internal_arithmetic":
            if formatted_diff:
                return (
                    "Please send the itemized expenditure breakdown and explain "
                    f"the difference of {formatted_diff} between the component "
                    "costs and the reported total.",
                    True,
                )
            return (
                "Please send the itemized expenditure breakdown and clarify "
                "how the component costs sum to the reported total.",
                False,
            )

        if check_type == "duplicate_bill":
            return (
                "Please clarify why the same bill number appears across multiple "
                "documents and send the original bills for review.",
                False,
            )

    if status == "Insufficient Evidence":
        if check_type == "missing_field":
            if field.endswith("_document"):
                doc_label = field_label.lower()
                return (
                    f"Please send a copy of the {doc_label} for review.",
                    False,
                )
            files = _non_csv_sources(finding)
            file_desc = ", ".join(files) if files else "the supporting document"
            return (
                f"Please send a copy of {file_desc} that clearly shows the {field_lower}.",
                False,
            )

        if check_type == "date_validity":
            files = _non_csv_sources(finding)
            file_desc = ", ".join(files) if files else "the supporting document"
            return (
                f"Please send a copy of {file_desc} with a clearly stated {field_lower}.",
                False,
            )

        if check_type in ("cross_document", "project_id_consistency", "internal_arithmetic"):
            return (
                f"Please send supporting document(s) that state the {field_lower} "
                "so it can be verified against the project record.",
                False,
            )

    return fallback, False


def _format_item(idx, finding):
    """Format one finding safely; fall back to plain text on unexpected values."""
    try:
        raw_field = finding.get("field")
        field_label = _readable_field(raw_field)
        status = str(finding.get("reliability_status") or "")
        explanation = _humanize_explanation(
            str(finding.get("explanation") or "").strip()
        )
        formatted_diff = _format_amount(finding.get("difference"))
        sources_line = _describe_sources(
            finding.get("sources"), status, field=raw_field
        )
        request_text, diff_used = _build_agency_request(
            finding, field_label, formatted_diff
        )

        lines = [f"<b>{idx}. {escape(field_label)}</b> ({escape(status)})"]
        if explanation:
            lines.append(f"<b>Issue noted:</b> {escape(explanation)}")
        if formatted_diff and not diff_used:
            lines.append(f"<b>Difference:</b> {escape(formatted_diff)}")
        if sources_line:
            lines.append(f"<b>{escape(sources_line.split(':', 1)[0])}:</b> "
                         f"{escape(sources_line.split(':', 1)[1].strip())}")
        if request_text:
            lines.append(f"<b>What we request from you:</b> {escape(request_text)}")
        return "<br/>".join(lines)
    except Exception:
        return escape(f"{idx}. {finding}")


def build_evidence_letter(report, addressee=DEFAULT_ADDRESSEE):
    """Build a neutral evidence-request letter PDF, or return None if all supported."""
    items = [
        f for f in report.get("findings", [])
        if isinstance(f, dict) and f.get("reliability_status") in REQUESTABLE_STATUSES
    ]
    if not items:
        return None

    recipient = addressee.strip() if isinstance(addressee, str) else ""
    if not recipient:
        recipient = DEFAULT_ADDRESSEE

    project_id = str(report.get("project_id", ""))
    today_str = date.today().strftime("%Y-%m-%d")

    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=50,
        rightMargin=50,
        topMargin=50,
        bottomMargin=50,
    )

    styles = getSampleStyleSheet()
    body = styles["BodyText"].clone("letter_body")
    body.fontSize = 10.5
    body.leading = 14

    item_style = styles["BodyText"].clone("letter_item")
    item_style.fontSize = 10.5
    item_style.leading = 14
    item_style.leftIndent = 14

    story = [
        Paragraph("Request for Clarification and Supporting Documents", styles["Title"]),
        Spacer(1, 8),
        Paragraph(
            f"<b>Date:</b> {escape(today_str)}<br/>"
            f"<b>Project ID:</b> {escape(project_id)}<br/>"
            f"<b>To:</b> {escape(recipient)}<br/>"
            f"<b>Subject:</b> Request for clarification and supporting documents "
            f"- Project {escape(project_id)}",
            body,
        ),
        Spacer(1, 12),
        Paragraph(
            f"During routine document review for project <b>{escape(project_id)}</b>, "
            "certain details in the submitted records could not be matched or verified "
            "with the available documents. This letter is solely a request for "
            "clarification and supporting records, and is not a finding of wrongdoing.",
            body,
        ),
        Spacer(1, 10),
        Paragraph(
            "Please review the items listed below and provide the corresponding "
            "supporting documents or clarification:",
            body,
        ),
        Spacer(1, 8),
    ]

    for idx, finding in enumerate(items, start=1):
        story.append(Paragraph(_format_item(idx, finding), item_style))
        story.append(Spacer(1, 8))

    story.append(Spacer(1, 6))
    story.append(Paragraph(
        f"Please send copies of the requested documents and your written clarification "
        f"for review within {REPLY_WITHIN_DAYS} days of receipt of this letter.",
        body,
    ))
    story.append(Spacer(1, 24))
    story.append(Paragraph(
        "Name: _________________________________<br/><br/>"
        "Designation: ___________________________<br/><br/>"
        "Date: __________________________________",
        body,
    ))

    doc.build(story)
    return buffer.getvalue()
