import pandas as pd
from pathlib import Path

from modules.extraction import process_document
from modules.verification import verify_project

BASE_DIR = Path(__file__).resolve().parent

# Load project records
df = pd.read_csv(
    BASE_DIR / "data" / "csv" / "project_records.csv"
)

# Select project
project_id = "MPL003"

project_record = df[
    df["project_id"] == project_id
].iloc[0].to_dict()

# Find actual PDF documents
project_folder = BASE_DIR / "data" / "documents" / project_id

pdf_files = [
    pdf for pdf in project_folder.glob("*.pdf")
    if pdf.name != "bill_scanned_test.pdf"
]

# Extract information from PDFs
extracted_documents = []

for pdf in pdf_files:
    print(f"\nProcessing: {pdf.name}")

    document = process_document(pdf)

    extracted_documents.append(document)

    print("Document type:", document["document_type"])
    print("Extracted fields:", len(document["fields"]))

# Verify extracted information
result = verify_project(
    project_record,
    extracted_documents
)

# Display results
print("\n================================")
print("PROJECT:", result["project_id"])
print("================================")

print("\nVERIFICATION FINDINGS:")

for finding in result["findings"]:
    print("\nField:", finding["field"])
    print("Check:", finding["check_type"])
    print("Result:", finding["result"])
    print("Explanation:", finding["explanation"])

    if "difference" in finding:
        print("Difference:", finding["difference"])

print("\nPDF EXTRACTION AND VERIFICATION COMPLETED!")