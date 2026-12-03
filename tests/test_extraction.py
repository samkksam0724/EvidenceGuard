from pathlib import Path

from modules.extraction import process_document


BASE_DIR = Path(__file__).resolve().parent.parent
DOCUMENT_DIR = BASE_DIR / "data" / "documents" / "MPL001"


def test_digital_bill_extraction():
    pdf_path = DOCUMENT_DIR / "bill.pdf"

    result = process_document(pdf_path)

    assert result["project_id"] == "MPL001"
    assert result["document_type"] == "bill"
    assert len(result["fields"]) > 0


def test_extracted_fields_have_required_structure():
    pdf_path = DOCUMENT_DIR / "bill.pdf"

    result = process_document(pdf_path)

    for field in result["fields"]:
        assert "field" in field
        assert "raw_value" in field
        assert "normalized_value" in field
        assert "confidence" in field
        assert "method" in field


def test_scanned_bill_ocr():
    pdf_path = DOCUMENT_DIR / "bill_scanned_test.pdf"

    if not pdf_path.exists():
        return

    result = process_document(pdf_path)

    assert result["project_id"] == "MPL001"
    assert len(result["fields"]) > 0

    assert all(
        field["method"] == "ocr"
        for field in result["fields"]
    )
    