"""Test cross-project duplicate bill detection on synthetic_dup and synthetic_eval."""

import sys
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

import modules.pdf_reader  # noqa: F401
from modules.duplicates import extract_bill_records, find_duplicate_bills
from modules.extraction import process_document

DUP_DIR = BASE_DIR / "data" / "synthetic_dup"
EVAL_DIR = BASE_DIR / "data" / "synthetic_eval"


def load_folder_bills(data_dir):
    """Load and extract bill records for all projects listed in project_records.csv."""
    records_df = pd.read_csv(data_dir / "project_records.csv", dtype=str)
    bill_records = []
    for _, row in records_df.iterrows():
        project_id = str(row["project_id"]).strip()
        project_docs_dir = data_dir / "documents" / project_id
        if not project_docs_dir.is_dir():
            continue

        documents = []
        for pdf_path in sorted(project_docs_dir.glob("*.pdf")):
            doc = process_document(str(pdf_path))
            doc["source_file"] = pdf_path.name
            documents.append(doc)

        bill_records.extend(extract_bill_records(project_id, documents))
    return len(records_df), bill_records


def main():
    print("=== 1. Synthetic Duplicate Test (data/synthetic_dup/) ===")
    dup_project_count, dup_bills = load_folder_bills(DUP_DIR)
    dup_found = find_duplicate_bills(dup_bills)

    print(f"Projects scanned: {dup_project_count} (bills loaded: {len(dup_bills)})")
    print(f"Pairs found ({len(dup_found)}):")
    if dup_found:
        for item in dup_found:
            print(f"  - {item['project_a']} <-> {item['project_b']}: {item['reason']}")
    else:
        print("  (none)")

    found_pairs = {
        tuple(sorted((item["project_a"], item["project_b"])))
        for item in dup_found
    }
    flagged_projects = {
        pid for item in dup_found for pid in (item["project_a"], item["project_b"])
    }

    caught_bill_num = ("DUP001", "DUP002") in found_pairs
    caught_vendor_amt_date = ("DUP003", "DUP004") in found_pairs
    control_not_flagged = "DUP005" not in flagged_projects
    missing_bill_not_flagged = "DUP006" not in flagged_projects
    no_unexpected_pairs = len(found_pairs) == 2
    wording_ok = all(
        "possible duplicate, needs review" in item["reason"].lower()
        and "fraud" not in item["reason"].lower()
        for item in dup_found
    )

    print("\nChecks:")
    print(f"  Same-bill-number pair (DUP001, DUP002) caught: {caught_bill_num}")
    print(f"  Same-vendor-amount-date pair (DUP003, DUP004) caught: {caught_vendor_amt_date}")
    print(f"  Negative control same-amount-only (DUP005) NOT flagged: {control_not_flagged}")
    print(f"  Missing-bill project (DUP006) skipped / NOT flagged: {missing_bill_not_flagged}")
    print(f"  Exact expected pair count (2): {no_unexpected_pairs}")
    print(f"  Wording uses 'possible duplicate, needs review' (no 'fraud'): {wording_ok}")

    print("\n=== 2. Missing-value & Same-project Guard Checks ===")
    edge_cases = [
        {"project_id": "X1", "vendor": None, "bill_number": None, "bill_amount": 1000, "bill_date": "2026-01-01"},
        {"project_id": "X2", "vendor": None, "bill_number": None, "bill_amount": 1000, "bill_date": "2026-01-01"},
        {"project_id": "X1", "vendor": "Vendor A", "bill_number": "INV-1", "bill_amount": 500, "bill_date": "2026-01-02"},
    ]
    edge_dups = find_duplicate_bills(edge_cases)
    missing_fields_ok = len(edge_dups) == 0
    print(f"  Missing bill numbers/vendors & same-project bills NOT flagged: {missing_fields_ok}")

    print("\n=== 3. Original Evaluation Dataset Check (data/synthetic_eval/) ===")
    eval_project_count, eval_bills = load_folder_bills(EVAL_DIR)
    eval_dups = find_duplicate_bills(eval_bills)
    eval_clean_ok = len(eval_dups) == 0
    print(f"Projects scanned: {eval_project_count} (bills loaded: {len(eval_bills)})")
    print(f"Duplicates found in synthetic_eval: {len(eval_dups)}")
    if eval_dups:
        for item in eval_dups:
            print(f"  - {item['project_a']} <-> {item['project_b']}: {item['reason']}")

    all_passed = all(
        [
            caught_bill_num,
            caught_vendor_amt_date,
            control_not_flagged,
            missing_bill_not_flagged,
            no_unexpected_pairs,
            wording_ok,
            missing_fields_ok,
            eval_clean_ok,
        ]
    )
    print(f"\nOVERALL RESULT: {'PASS' if all_passed else 'FAIL'}")
    sys.exit(0 if all_passed else 1)


if __name__ == "__main__":
    main()
