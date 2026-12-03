
import os
import shutil
import tempfile

import pytesseract

from modules.extraction import process_document


def configure_tesseract():
    """Find Tesseract through PATH or its default Windows location."""

    # Option 1: Check whether Tesseract is available through system PATH.
    tesseract_path = shutil.which("tesseract")

    if tesseract_path:
        pytesseract.pytesseract.tesseract_cmd = tesseract_path
        return tesseract_path

    # Option 2: Check the default Windows installation directory.
    default_path = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

    if os.path.isfile(default_path):
        pytesseract.pytesseract.tesseract_cmd = default_path
        return default_path

    # Option 3: Leave the default command.
    # Digital PDFs can still be processed without Tesseract.
    pytesseract.pytesseract.tesseract_cmd = "tesseract"
    return None


TESSERACT_PATH = configure_tesseract()


def read_uploaded_pdfs(uploaded_files):
    """Run PDF extraction on each uploaded PDF."""

    documents = []

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        for uploaded in uploaded_files:
            path = os.path.join(folder, os.path.basename(uploaded.name))

            with open(path, "wb") as f:
                f.write(uploaded.getvalue())

            try:
                document = process_document(path)

            except pytesseract.pytesseract.TesseractNotFoundError as error:
                raise RuntimeError(
                    "Tesseract OCR was not found. Install Tesseract OCR "
                    "or add its installation directory to your system PATH."
                ) from error

            document["source_file"] = uploaded.name
            documents.append(document)

    return documents
