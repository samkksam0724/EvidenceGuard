from pathlib import Path
from modules.extraction import process_document

BASE_DIR = Path(__file__).resolve().parent
DOCUMENT_DIR = BASE_DIR / "data" / "documents" / "MPL001"

pdf_files = [
    "sanction_order.pdf",
    "expenditure_statement.pdf",
    "bill.pdf",
    "completion_report.pdf",
    "bill_scanned_test.pdf"
]

total_fields = 0
extracted_fields = 0

print("\n========== EXTRACTION EVALUATION ==========")

for filename in pdf_files:
    pdf_path = DOCUMENT_DIR / filename

    print(f"\nDocument: {filename}")

    result = process_document(pdf_path)

    fields = result["fields"]

    total_fields += len(fields)
    extracted_fields += sum(
        1 for field in fields
        if field["normalized_value"] not in (None, "")
    )

    print("Document type:", result["document_type"])
    print("Extraction method:", fields[0]["method"] if fields else "None")
    print("Total fields extracted:", len(fields))

    for field in fields:
        print(
            f'{field["field"]}: '
            f'{field["normalized_value"]}'
        )

    print("--------------------------------")

print("\n========== SUMMARY ==========")
print("Total extracted fields:", total_fields)
print("Successfully populated fields:", extracted_fields)

if total_fields:
    rate = (extracted_fields / total_fields) * 100
    print(f"Field population rate: {rate:.2f}%")

print("\nEVALUATION COMPLETED!")