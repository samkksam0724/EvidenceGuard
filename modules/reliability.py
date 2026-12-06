from modules.guidelines import get_references

STATUS_SUPPORTED = "Supported"
STATUS_CONFLICTING = "Conflicting"
STATUS_INSUFFICIENT = "Insufficient Evidence"
STATUS_UNREADABLE = "Unreadable"

OCR_CONFIDENCE_THRESHOLD = 60

# Order of importance for the overall project status
STATUS_PRIORITY = [
    STATUS_CONFLICTING,
    STATUS_UNREADABLE,
    STATUS_INSUFFICIENT,
    STATUS_SUPPORTED,
]

# What to ask for when two sources disagree on a field
CONFLICT_REQUESTS = {
    "expenditure_amount": (
        "Request the original bill and expenditure statement, and ask the "
        "implementing agency to explain the difference"
    ),
    "sanctioned_amount": (
        "Request the original sanction order and confirm the sanctioned "
        "amount with the sanctioning authority"
    ),
    "sanction_date": "Request the original sanction order to confirm the date",
    "completion_date": (
        "Request the original completion report and confirm the completion "
        "date with the implementing agency"
    ),
    "bill_date": "Request the original bill to confirm the bill date",
    "project_id": "Request the original documents and confirm the correct project ID",
    "overspend": (
        "Request the sanction order, any revised sanction and the "
        "expenditure statement, and ask the implementing agency to "
        "justify spending above the sanctioned amount"
    ),
    "late_bill": (
        "Request the original bill and the completion report, and ask "
        "the implementing agency to explain why the bill is dated after "
        "completion"
    ),
}


def _confidence(source):
    """Extraction confidence of one source (None = no score, e.g. the CSV)."""
    return source.get("confidence", source.get("ocr_confidence"))


def _is_unreliable(source):
    """True if this one source was extracted with too little confidence."""
    confidence = _confidence(source)
    return confidence is not None and confidence < OCR_CONFIDENCE_THRESHOLD


def _unreliable_files(sources):
    """Names of the documents whose extraction can't be trusted."""
    names = []
    for source in sources:
        if _is_unreliable(source):
            name = source.get("source_file", "unknown document")
            if name not in names:
                names.append(name)
    return names


def _values_disagree(sources):
    """True if the readable sources hold different normalized values."""
    values = [
        s.get("normalized_value")
        for s in sources
        if s.get("normalized_value") is not None
    ]
    return any(value != values[0] for value in values[1:])


def _has_unparseable_value(sources):
    """A value was found in the document but could not be normalized."""
    for source in sources:
        value = source.get("value")
        if (
            isinstance(value, (str, int, float))
            and value != ""
            and source.get("normalized_value") is None
        ):
            return True
    return False


def assess_finding(finding):
    """Map one verification finding to one of the four statuses."""
    sources = finding.get("sources", [])
    result = finding.get("result")

    unreliable = [s for s in sources if _is_unreliable(s)]
    readable = [s for s in sources if not _is_unreliable(s)]

    if unreliable:
        # Sources we can read may still disagree with each other.
        # That conflict is real, so it is not hidden by the poor scan.
        if result == "conflict" and _values_disagree(readable):
            return STATUS_CONFLICTING
        # Otherwise one document can't be trusted, so we abstain.
        return STATUS_UNREADABLE

    if result == "conflict":
        return STATUS_CONFLICTING

    if result == "pass":
        return STATUS_SUPPORTED

    # result == "unable"
    if finding.get("check_type") == "missing_field":
        return STATUS_INSUFFICIENT

    if _has_unparseable_value(sources):
        return STATUS_UNREADABLE

    return STATUS_INSUFFICIENT


def _source_name(finding):
    for source in finding.get("sources", []):
        name = source.get("source_file")
        if name and name != "project_records.csv":
            return name
    return "the supporting document"


def suggest_evidence(finding, status):
    """Say what the reviewer should ask for. Empty text if nothing is needed."""
    field = finding.get("field", "this field")

    if status == STATUS_SUPPORTED:
        return ""

    if status == STATUS_CONFLICTING:
        text = CONFLICT_REQUESTS.get(
            field,
            f"Request the original documents for {field} and ask the "
            "implementing agency to explain the mismatch",
        )
        difference = finding.get("difference")
        if difference not in (None, "", 0):
            text += f" (difference: Rs. {difference})"
        return text

    if status == STATUS_UNREADABLE:
        files = _unreliable_files(finding.get("sources", []))
        names = ", ".join(files) if files else _source_name(finding)
        return (
            f"Request a clearer or digital copy of {names}, "
            f"so {field} can be read reliably"
        )

    # Insufficient Evidence
    if finding.get("check_type") == "missing_field":
        return (
            f"Request a copy of {_source_name(finding)} "
            f"that clearly shows {field}"
        )

    return (
        f"Request supporting document(s) that state {field}, "
        "so it can be compared with the project record"
    )


def assess_project(verification_result):
    """Assess every finding and give one overall status for the project."""
    assessed = []

    for finding in verification_result["findings"]:
        item = dict(finding)
        status = assess_finding(finding)
        item["reliability_status"] = status
        item["suggested_evidence"] = suggest_evidence(finding, status)
        item["guideline_references"] = (
            [] if status == STATUS_SUPPORTED else get_references(finding)
        )
        item["unreliable_sources"] = _unreliable_files(finding.get("sources", []))
        assessed.append(item)

    counts = {status: 0 for status in STATUS_PRIORITY}
    for item in assessed:
        counts[item["reliability_status"]] += 1

    overall = STATUS_SUPPORTED
    for status in STATUS_PRIORITY:
        if counts[status] > 0:
            overall = status
            break

    return {
        "project_id": verification_result["project_id"],
        "overall_status": overall,
        "status_counts": counts,
        "findings": assessed,
    }