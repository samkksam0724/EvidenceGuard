# EvidenceGuard – PDF Ingestion, OCR and Information Extraction

## 1. Overview

This module is responsible for reading project-related PDF documents, extracting relevant information and converting the extracted values into a standardized format.

It supports both digital PDFs and scanned PDFs using OCR.

The implementation consists of three Python modules:

- `ingestion.py`
- `extraction.py`
- `normalization.py`

## 2. PDF Ingestion – ingestion.py

The ingestion module handles reading PDF documents and extracting text from their pages.

### Main Functions

**extract_pdf_text(pdf_path)**

- Opens a PDF using PyMuPDF.
- Extracts text from each page.
- Stores the page number and extracted text.

**detect_pdf_type(extracted_pages)**

Identifies the PDF type based on extracted page text.

It supports:

- Digital PDFs
- Scanned PDFs
- Mixed PDFs

**extract_text_using_ocr(pdf_path)**

- Opens the PDF.
- Converts pages into images.
- Uses Tesseract OCR to extract text.

**process_pdf(pdf_path)**

This is the main processing function.

It:

1. Opens the PDF.
2. Checks each page for digital text.
3. Uses direct text extraction for digital pages.
4. Uses OCR for scanned pages.
5. Calculates average OCR confidence for scanned pages.
6. Identifies the overall PDF type.
7. Returns page-wise extraction results.

### Technologies Used

- PyMuPDF
- Tesseract OCR
- Pytesseract
- Pillow

## 3. Information Extraction – extraction.py

The extraction module identifies important information from the text obtained during PDF ingestion.

It uses Python regular expressions (Regex) to identify field values.

### Extracted Fields

| Field               | Description                     |
| ------------------- | ------------------------------- |
| project_id          | Project identification number   |
| work_name           | Name of the project work        |
| location            | Project location                |
| sanctioned_amount   | Approved project amount         |
| expenditure_amount  | Reported expenditure            |
| sanction_date       | Date of sanction                |
| completion_date     | Project completion date         |
| implementing_agency | Responsible implementing agency |
| vendor              | Vendor or supplier name         |
| bill_number         | Bill identification number      |
| bill_date           | Date of the bill                |

### Main Functions

- `extract_project_id()` – Extracts the project ID.
- `extract_work_name()` – Extracts the work name.
- `extract_location()` – Extracts the project location.
- `extract_sanctioned_amount()` – Extracts the sanctioned amount.
- `extract_expenditure_amount()` – Extracts expenditure information.
- `extract_sanction_date()` – Extracts the sanction date.
- `extract_completion_date()` – Extracts the completion date.
- `extract_implementing_agency()` – Extracts the implementing agency.
- `extract_vendor()` – Extracts the vendor name.
- `extract_bill_number()` – Extracts the bill number.
- `extract_bill_date()` – Extracts the bill date.

**extract_all_fields(text)**

Combines the individual extraction functions and returns all identified fields.

**normalize_extracted_fields(extracted_data)**

Passes extracted values to the appropriate normalization functions.

**identify_document_type(pdf_path)**

Identifies the document type using its filename.

Supported document types:

- Sanction order
- Expenditure statement
- Completion report
- Bill

**process_document(pdf_path)**

Acts as the main entry point for document processing.

It:

1. Processes the PDF using the ingestion module.
2. Identifies its document type.
3. Extracts information page by page.
4. Normalizes extracted values.
5. Records the extraction method, page number and confidence.
6. Returns structured extraction results.

## 4. Data Normalization – normalization.py

The normalization module standardizes extracted values so that they can be compared consistently during verification.

### Main Functions

**normalize_amount(value)**

- Removes currency symbols and labels.
- Removes commas and unnecessary spaces.
- Converts amounts into numeric values.
- Handles missing and invalid values.

Example:

`₹11,50,000` → `1150000`

**normalize_date(value)**

Converts supported date formats into ISO format.

Example:

`10/01/2026` → `2026-01-10`

**normalize_project_id(value)**

- Converts project IDs to uppercase.
- Corrects common OCR confusion between the letters O and the digit 0 for IDs matching the MPL plus three-character pattern.

Example:

`MPLOO1` → `MPL001`

**normalize_text(value)**

- Removes leading and trailing spaces.
- Replaces repeated whitespace with a single space.
- Supports optional case-insensitive normalization.

## 5. Structured Output

The `process_document()` function returns a dictionary containing:

- `project_id`
- `document_type`
- `source_file`
- `fields`

Each extracted field contains:

| Attribute        | Description                     |
| ---------------- | ------------------------------- |
| field            | Name of the extracted field     |
| raw_value        | Original extracted value        |
| normalized_value | Standardized value              |
| page             | PDF page number                 |
| confidence       | OCR confidence, when applicable |
| method           | Extraction method               |

Supported extraction methods:

- `pdf_text`
- `ocr`

The structured output is passed to the verification module for cross-document comparison.

## 6. Testing

Automated tests are maintained in:

`tests/test_extraction.py`

The tests cover:

1. Digital PDF extraction.
2. Extracted field structure.
3. Scanned PDF OCR.

All three automated tests passed successfully.

## 7. Extraction Evaluation

The evaluation script is:

`evaluate_extraction.py`

Five documents from project MPL001 were evaluated:

- Sanction order
- Expenditure statement
- Bill
- Completion report
- Scanned bill

### Evaluation Results

| Document              | Method   | Fields Extracted |
| --------------------- | -------- | ---------------: |
| Sanction order        | PDF text |                6 |
| Expenditure statement | PDF text |                4 |
| Bill                  | PDF text |                6 |
| Completion report     | PDF text |                6 |
| Scanned bill          | OCR      |                6 |
| **Total**             |          |           **28** |

All 28 extracted field records contained populated normalized values.

**Field population rate: 100%**

This result measures field population, not independently verified extraction accuracy.

## 8. Conclusion

The EvidenceGuard ingestion and extraction module successfully processes the tested digital and scanned PDF documents.

It extracts relevant project information, standardizes values and produces structured output for further verification.

The module supports the project's objective of checking the consistency and reliability of documents submitted for MPLADS projects.
