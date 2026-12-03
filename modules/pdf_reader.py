import os
import tempfile

import pytesseract

from modules.extraction import process_document

# Tell pytesseract where Tesseract is installed (Windows)
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"


def read_uploaded_pdfs(uploaded_files):
    """Run Bhumika's extraction on each uploaded PDF.

    Each file is saved under its ORIGINAL name, because her code finds the
    document type from the file name (bill.pdf, sanction_order.pdf, ...).
    """
    documents = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        for uploaded in uploaded_files:
            path = os.path.join(folder, os.path.basename(uploaded.name))
            with open(path, "wb") as f:
                f.write(uploaded.getvalue())

            document = process_document(path)
            document["source_file"] = uploaded.name  # not the temp path
            documents.append(document)
    return documents