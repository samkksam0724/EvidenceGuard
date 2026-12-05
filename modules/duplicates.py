"""Cross-project duplicate bill detection for EvidenceGuard."""

from modules.normalization import normalize_amount, normalize_date, normalize_text


def _safe_normalize_amount(value):
    """Normalize an amount value, returning None if missing or invalid."""
    try:
        return normalize_amount(value)
    except ValueError:
        return None


def _safe_normalize_date(value):
    """Normalize a date value to YYYY-MM-DD, returning None if missing or invalid."""
    try:
        return normalize_date(value)
    except ValueError:
        return None


def extract_bill_records(project_id, documents):
    """
    Extract bill comparison records for one project from its processed documents.

    Always keys each bill by the supplied project_id (from the CSV / folder name)
    rather than any Project ID printed inside the PDF. Projects without a bill
    document produce an empty list and are skipped during comparison.
    """
    pid = str(project_id).strip() if project_id is not None else ""
    if not pid:
        return []

    records = []
    for document in documents or []:
        if document.get("document_type") != "bill":
            continue

        field_values = {}
        for item in document.get("fields", []):
            field_name = item.get("field")
            if field_name in {"vendor", "bill_number", "expenditure_amount", "bill_date"}:
                value = item.get("normalized_value")
                if value is None:
                    value = item.get("raw_value")
                field_values[field_name] = value

        records.append(
            {
                "project_id": pid,
                "vendor": field_values.get("vendor"),
                "bill_number": field_values.get("bill_number"),
                "bill_amount": field_values.get("expenditure_amount"),
                "bill_date": field_values.get("bill_date"),
            }
        )

    return records


def find_duplicate_bills(project_bills):
    """
    Identify possible duplicate bills across different projects.

    Two bills from DIFFERENT projects are flagged as a "possible duplicate,
    needs review" if:
      (a) they share the same non-missing bill number, OR
      (b) they share the same non-missing vendor, normalized bill amount,
          and normalized bill date.

    Matching bill amount alone is never flagged, and missing values (such as
    missing bill numbers or missing vendors) are never treated as matches.

    Args:
        project_bills: Iterable of dicts containing project_id, vendor,
            bill_number, bill_amount (or expenditure_amount), and bill_date.

    Returns:
        List of dicts with keys: project_a, project_b, reason.
    """
    prepared = []
    for entry in project_bills or []:
        project_id = str(entry.get("project_id", "")).strip()
        if not project_id:
            continue

        raw_amount = entry.get("bill_amount")
        if raw_amount is None:
            raw_amount = entry.get("expenditure_amount")

        prepared.append(
            {
                "project_id": project_id,
                "bill_number": normalize_text(entry.get("bill_number"), casefold=True),
                "vendor": normalize_text(entry.get("vendor"), casefold=True),
                "bill_amount": _safe_normalize_amount(raw_amount),
                "bill_date": _safe_normalize_date(entry.get("bill_date")),
            }
        )

    duplicates = []
    for i in range(len(prepared)):
        bill_a = prepared[i]
        for j in range(i + 1, len(prepared)):
            bill_b = prepared[j]

            # Only compare bills belonging to different projects.
            if bill_a["project_id"] == bill_b["project_id"]:
                continue

            same_bill_number = (
                bill_a["bill_number"] is not None
                and bill_a["bill_number"] == bill_b["bill_number"]
            )
            same_vendor_amount_date = (
                bill_a["vendor"] is not None
                and bill_a["bill_amount"] is not None
                and bill_a["bill_date"] is not None
                and bill_a["vendor"] == bill_b["vendor"]
                and bill_a["bill_amount"] == bill_b["bill_amount"]
                and bill_a["bill_date"] == bill_b["bill_date"]
            )

            if not (same_bill_number or same_vendor_amount_date):
                continue

            if same_bill_number and same_vendor_amount_date:
                detail = "same bill number and same vendor, bill amount, and bill date"
            elif same_bill_number:
                detail = "same bill number"
            else:
                detail = "same vendor, bill amount, and bill date"

            duplicates.append(
                {
                    "project_a": bill_a["project_id"],
                    "project_b": bill_b["project_id"],
                    "reason": f"Possible duplicate, needs review: {detail}",
                }
            )

    return duplicates
