from modules.normalization import normalize_amount, normalize_date
from modules.verification import (
    FIELD_ALIASES,
    create_finding,
    extract_fields,
    make_source,
)

CSV_SOURCE = "project_records.csv"


def _amount(value):
    try:
        return normalize_amount(value)
    except (ValueError, TypeError):
        return None


def _date(value):
    try:
        return normalize_date(value)
    except (ValueError, TypeError):
        return None


def _document_items(documents, field):
    """Yield (source_file, item) for every document field mapped to `field`."""
    for document in documents:
        source_file = document.get("source_file", "Unknown document")
        for original, item in extract_fields(document).items():
            if FIELD_ALIASES.get(original, original) == field:
                yield source_file, item


def _doc_source(source_file, item, normalized):
    return make_source(
        source_file,
        item.get("raw_value"),
        normalized,
        item.get("page"),
        item.get("confidence"),
    )


def check_overspend(record, documents):
    """Red flag: expenditure is greater than the sanctioned amount."""
    # Sanctioned amount: the CSV first, then the sanction order.
    sanctioned = _amount(record.get("sanctioned_amount"))
    sanction_source = None
    if sanctioned is not None:
        sanction_source = make_source(
            CSV_SOURCE, record.get("sanctioned_amount"), sanctioned
        )
    else:
        for source_file, item in _document_items(documents, "sanctioned_amount"):
            value = _amount(item.get("raw_value"))
            if value is not None:
                sanctioned = value
                sanction_source = _doc_source(source_file, item, value)
                break

    if sanctioned is None:
        return None

    # Every expenditure value we can read: CSV plus documents.
    spent = []
    csv_spent = _amount(record.get("expenditure_amount"))
    if csv_spent is not None:
        spent.append(make_source(
            CSV_SOURCE, record.get("expenditure_amount"), csv_spent
        ))
    for source_file, item in _document_items(documents, "expenditure_amount"):
        value = _amount(item.get("raw_value"))
        if value is not None:
            spent.append(_doc_source(source_file, item, value))

    over = [s for s in spent if s["normalized_value"] > sanctioned]
    if not over:
        return None

    highest = max(s["normalized_value"] for s in over)
    return create_finding(
        "overspend",
        [sanction_source] + over,
        "red_flag",
        "conflict",
        f"Red flag: expenditure (Rs. {highest:,}) is greater than the "
        f"sanctioned amount (Rs. {sanctioned:,}).",
        highest - sanctioned,
    )


def check_late_bill(record, documents):
    """Red flag: a bill is dated after the project completion date."""
    # Completion date: the CSV first, then the completion report.
    completion = _date(record.get("completion_date"))
    completion_source = None
    if completion is not None:
        completion_source = make_source(
            CSV_SOURCE, record.get("completion_date"), completion
        )
    else:
        for source_file, item in _document_items(documents, "completion_date"):
            value = _date(item.get("raw_value"))
            if value is not None:
                completion = value
                completion_source = _doc_source(source_file, item, value)
                break

    if completion is None:
        return None

    late = []
    for source_file, item in _document_items(documents, "bill_date"):
        value = _date(item.get("raw_value"))
        if value is not None and value > completion:
            late.append(_doc_source(source_file, item, value))

    if not late:
        return None

    return create_finding(
        "late_bill",
        [completion_source] + late,
        "red_flag",
        "conflict",
        "Red flag: the bill is dated after the project completion date.",
    )


def check_red_flags(record, documents):
    """Run every red-flag rule. Only rules that fire produce a finding."""
    findings = []
    for rule in (check_overspend, check_late_bill):
        finding = rule(record, documents)
        if finding is not None:
            findings.append(finding)
    return findings