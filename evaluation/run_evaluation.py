import sys
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

# Importing pdf_reader sets up the Tesseract path, which scanned or
# damaged PDFs need. Digital PDFs work without it.
import modules.pdf_reader  # noqa: F401
from modules.extraction import process_document
from modules.reliability import (
    STATUS_CONFLICTING,
    STATUS_INSUFFICIENT,
    STATUS_SUPPORTED,
    assess_project,
)
from modules.verification import verify_project

DEFAULT_DIR = BASE_DIR / "data" / "synthetic_eval"

EXPECTED = {
    "Supported": STATUS_SUPPORTED,
    "Conflicting": STATUS_CONFLICTING,
    "Insufficient Evidence": STATUS_INSUFFICIENT,
}


def load_documents(folder):
    documents = []
    for pdf in sorted(folder.glob("*.pdf")):
        document = process_document(str(pdf))
        document["source_file"] = pdf.name
        documents.append(document)
    return documents


def main():
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_DIR
    if not folder.is_absolute():
        folder = BASE_DIR / folder

    records = pd.read_csv(folder / "project_records.csv", dtype=str)
    records = records.set_index("project_id")
    truth = pd.read_csv(folder / "ground_truth.csv", dtype=str)

    rows = []
    for _, t in truth.iterrows():
        pid = t["project_id"]
        try:
            record = records.loc[pid].to_dict()
            record["project_id"] = pid
            documents = load_documents(folder / "documents" / pid)
            report = assess_project(verify_project(record, documents))
            predicted = report["overall_status"]
            conflict_fields = sorted({
                f["field"] for f in report["findings"]
                if f["reliability_status"] == STATUS_CONFLICTING
            })
        except Exception as error:
            predicted = "ERROR"
            conflict_fields = [str(error)[:80]]

        expected = EXPECTED[t["expected_status"]]
        status_ok = predicted == expected
        if expected == STATUS_CONFLICTING:
            field_ok = t["field"] in conflict_fields
        else:
            field_ok = True

        rows.append({
            "project_id": pid,
            "error_type": t["error_type"],
            "expected_status": expected,
            "predicted_status": predicted,
            "expected_field": t["field"],
            "conflict_fields": ";".join(conflict_fields),
            "correct": status_ok and field_ok,
        })

    df = pd.DataFrame(rows)
    df.to_csv(folder / "results.csv", index=False)

    clean = df[df["error_type"] == "clean"]
    errors = df[df["error_type"] != "clean"]
    false_alarms = (clean["predicted_status"] != STATUS_SUPPORTED).sum()

    print(f"\nFolder: {folder}")
    print(f"Projects evaluated: {len(df)}")
    print(f"Errors caught correctly: {errors['correct'].sum()} of {len(errors)}")
    print(f"Clean projects wrongly flagged: {false_alarms} of {len(clean)}")
    print(f"Overall correct: {df['correct'].sum()} of {len(df)}")
    print("\nBy error type (correct / total):")
    print(df.groupby("error_type")["correct"].agg(["sum", "count"]).to_string())
    print("\nProjects the app got wrong:")
    wrong = df[~df["correct"]]
    print(wrong.to_string(index=False) if len(wrong) else "None")


if __name__ == "__main__":
    main()