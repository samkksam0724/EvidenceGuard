import re
from modules.normalization import (
    normalize_amount,
    normalize_date,
    normalize_project_id,
    normalize_text
)
from modules.ingestion import process_pdf
def extract_project_id(text):

    match = re.search(
        r"Project\s*ID\s*:\s*([A-Za-z0-9-]+)",
        text,
        re.IGNORECASE
    )

    if match:
        return match.group(1)

    return None
def extract_work_name(text):

    match = re.search(
        r"Work\s*Name\s*:\s*(.+)",
        text,
        re.IGNORECASE
    )

    if match:
        return match.group(1).strip()

    return None
def extract_location(text):

    match = re.search(
        r"Location\s*:\s*(.+)",
        text,
        re.IGNORECASE
    )

    if match:
        return match.group(1).strip()

    return None
def extract_sanctioned_amount(text):

    match = re.search(
        r"Sanctioned\s*Amount\s*:\s*(.+)",
        text,
        re.IGNORECASE
    )

    if match:
        return match.group(1).strip()

    return None
def extract_expenditure_amount(text):
    match = re.search(
        r"(?:Expenditure Amount|Bill Amount|Reported Expenditure|Total Expenditure)\s*:\s*(.+)",
        text,
        re.IGNORECASE
    )
    if match:
        return match.group(1).strip()
    return None
def extract_sanction_date(text):

    match = re.search(
        r"Sanction Date\s*:\s*(.+)",
        text,
        re.IGNORECASE
    )

    if match:
        return match.group(1).strip()

    return None
def extract_completion_date(text):

    match = re.search(
        r"Completion Date\s*:\s*(.+)",
        text,
        re.IGNORECASE
    )

    if match:
        return match.group(1).strip()

    return None
def extract_implementing_agency(text):

    match = re.search(
        r"Implementing Agency\s*:\s*(.+)",
        text,
        re.IGNORECASE
    )

    if match:
        return match.group(1).strip()

    return None
def extract_vendor(text):

    match = re.search(
        r"Vendor\s*:\s*(.+)",
        text,
        re.IGNORECASE
    )

    if match:
        return match.group(1).strip()

    return None
def extract_bill_number(text):

    match = re.search(
        r"Bill Number\s*:\s*(.+)",
        text,
        re.IGNORECASE
    )

    if match:
        return match.group(1).strip()

    return None
def extract_bill_date(text):

    match = re.search(
        r"Bill Date\s*:\s*(.+)",
        text,
        re.IGNORECASE
    )

    if match:
        return match.group(1).strip()

    return None
def extract_all_fields(text):

    extracted_data = {
        "project_id": extract_project_id(text),
        "work_name": extract_work_name(text),
        "location": extract_location(text),
        "sanctioned_amount": extract_sanctioned_amount(text),
        "expenditure_amount": extract_expenditure_amount(text),
        "sanction_date": extract_sanction_date(text),
        "completion_date": extract_completion_date(text),
        "implementing_agency": extract_implementing_agency(text),
        "vendor": extract_vendor(text),
        "bill_number": extract_bill_number(text),
        "bill_date": extract_bill_date(text)
    }

    return extracted_data
def normalize_extracted_fields(extracted_data):

    normalized_data = {}

    for field, value in extracted_data.items():

        if value is None:
            normalized_data[field] = None

        elif field in ["sanctioned_amount", "expenditure_amount"]:
            normalized_data[field] = normalize_amount(value)

        elif field in ["sanction_date", "completion_date", "bill_date"]:
            normalized_data[field] = normalize_date(value)

        elif field == "project_id":
            normalized_data[field] = normalize_project_id(value)

        else:
            normalized_data[field] = normalize_text(value)

    return normalized_data
def process_extracted_text(text):

    extracted_data = extract_all_fields(text)

    normalized_data = normalize_extracted_fields(extracted_data)

    return {
        "raw_fields": extracted_data,
        "normalized_fields": normalized_data
    }
def identify_document_type(pdf_path):
    filename = str(pdf_path).lower()

    for document_type in [
        "sanction_order",
        "expenditure_statement",
        "completion_report",
        "bill"
    ]:
        if document_type in filename:
            return document_type

    return None
def process_document(pdf_path):
    pdf_result = process_pdf(pdf_path)

    document_type = identify_document_type(pdf_path)

    fields = []
    project_id = None

    for page in pdf_result["pages"]:
        extracted = process_extracted_text(page["text"])

        for field, raw_value in extracted["raw_fields"].items():

            if raw_value is None:
                continue

            normalized_value = extracted["normalized_fields"][field]

            fields.append({
                "field": field,
                "raw_value": raw_value,
                "normalized_value": normalized_value,
                "page": page["page"],
                "confidence": page["confidence"],
                "method": page["method"]
            })

            if field == "project_id":
                project_id = normalized_value

    return {
        "project_id": project_id,
        "document_type": document_type,
        "source_file": str(pdf_path),
        "fields": fields
    }