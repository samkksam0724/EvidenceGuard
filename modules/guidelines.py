"""Guideline references attached to verification findings.

Source: Members of Parliament Local Area Development Scheme (MPLADS)
Guidelines, Ministry of Statistics and Programme Implementation,
in force from 1 April 2023.

The guidelines do not say that documents must match each other, so these
are related provisions that explain why a mismatch matters. They are not
claims that a rule was broken.
"""

SOURCE = "MPLADS Guidelines (1 April 2023)"

# Paragraph id -> short summary, written in our own words.
PARAGRAPHS = {
    "3.2.3": "A work whose estimated cost is higher than the amount the MP "
             "indicated can be sanctioned only if the MP has agreed to and "
             "allocated the full estimated cost.",
    "3.2.5": "The total estimated cost of all works sanctioned for an MP in "
             "a financial year must stay within that MP's entitlement.",
    "3.2.12": "The sanction letter sets a completion time limit for the "
              "implementing agency, generally not more than one year. A "
              "longer period needs a justification in the sanction letter.",
    "3.2.15": "Once a work has been sanctioned, its work and site cannot "
              "be changed.",
    "3.2.17": "A completed work is put to public use, and a plaque shows "
              "its cost and its commencement, completion and inauguration "
              "dates.",
    "4.3.4": "Material breaches of the guidelines, such as diversion of "
             "funds, inordinate delay or leakages, make the officials and "
             "agencies responsible liable to disciplinary action.",
    "4.5.3": "The district authority keeps a work register for each MP "
             "showing the position of every recommended work, with "
             "photographs once the work is complete.",
    "10.4.9": "Drawing limits of implementing agencies are fixed from the "
              "sanctioned amount of the works assigned to them.",
    "10.7.1": "Payments are made directly to vendors, and only after the "
              "implementing agency authorizes them.",
    "11.1": "Implementing agencies and state authorities keep books of "
            "accounts as per the state or UT procedure.",
    "11.2": "When a work is completed, the agency finalizes its accounts "
            "quickly and furnishes a Utilization Certificate.",
    "11.4.1": "A Utilization Certificate in the Annexure-VI format is "
              "furnished whenever a payment is made to the vendor.",
    "11.4.2": "All accounts and the Utilization Certificates are audited by "
              "chartered accountants, local fund auditors or statutory "
              "auditors.",
    "Annexure-VI": "The Utilization Certificate records the name and "
                   "location of the work, the sanction date, the sanctioned "
                   "amount, and the payment approval and UTR details.",
    "Annexure-VII": "The audit certificate confirms that expenditure in the "
                    "accounts is reflected in the Utilization Certificates "
                    "and that no funds were diverted.",
}

# (field, check_type) -> paragraph ids
BY_FIELD_AND_CHECK = {
    ("sanctioned_amount", "cross_document"): ["3.2.3", "3.2.5", "Annexure-VI"],
    ("expenditure_amount", "cross_document"): ["10.4.9", "11.4.1", "Annexure-VII"],
    ("project_id", "project_id_consistency"): ["4.5.3", "11.4.1"],
    ("location", "location_consistency"): ["3.2.15", "Annexure-VI"],
    ("completion_date", "date_consistency"): ["3.2.12", "3.2.17"],
    ("sanction_date", "date_consistency"): ["3.2.12", "Annexure-VI"],
    ("date_order", "logical_date_order"): ["3.2.12", "11.2"],
    ("expenditure_breakdown", "internal_arithmetic"): ["11.4.2", "Annexure-VII"],
    ("bill_number", "duplicate_bill"): ["4.3.4", "10.7.1"],
    ("bill_document", "missing_field"): ["10.7.1", "11.4.1", "Annexure-VI"],
    ("completion_report_document", "missing_field"): ["11.2", "3.2.17", "4.5.3"],
    ("sanction_order_document", "missing_field"): ["3.2.12", "Annexure-VI"],
    ("expenditure_statement_document", "missing_field"): ["11.1", "11.4.1"],
}

# Used when no exact (field, check_type) entry exists.
BY_CHECK = {
    "missing_field": ["11.4.1", "Annexure-VI"],
    "project_id_consistency": ["4.5.3"],
}


def _label(paragraph_id):
    if paragraph_id.startswith("Annexure"):
        return paragraph_id
    return f"Para {paragraph_id}"


def get_references(finding):
    """Return the guideline provisions related to one finding."""
    key = (finding.get("field"), finding.get("check_type"))
    ids = BY_FIELD_AND_CHECK.get(key)

    if ids is None:
        ids = BY_CHECK.get(finding.get("check_type"), [])

    return [
        {
            "reference": _label(paragraph_id),
            "source": SOURCE,
            "summary": PARAGRAPHS[paragraph_id],
        }
        for paragraph_id in ids
    ]