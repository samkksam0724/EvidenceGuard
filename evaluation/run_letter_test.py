import re
import sys
from pathlib import Path

import pandas as pd
import pymupdf

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

import modules.pdf_reader  # noqa: F401
from modules.extraction import process_document
from modules.letter import (
    DEFAULT_ADDRESSEE,
    READABLE_FIELDS,
    REPLY_WITHIN_DAYS,
    REQUESTABLE_STATUSES,
    _format_amount,
    _readable_field,
    build_evidence_letter,
)
from modules.reliability import assess_project
from modules.verification import verify_project

DATA_DIR = BASE_DIR / "data" / "synthetic_eval"
FORBIDDEN_WORDS = ("fraud", "violation", "irregularity")


def normalize_ws(text):
    return " ".join(str(text).split())


def extract_pdf_text(pdf_bytes):
    doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    try:
        return "\n".join(page.get_text() for page in doc)
    finally:
        doc.close()


def load_documents(folder):
    documents = []
    for pdf in sorted(folder.glob("*.pdf")):
        document = process_document(str(pdf))
        document["source_file"] = pdf.name
        documents.append(document)
    return documents


def run_project(records, project_id):
    record = records.loc[project_id].to_dict()
    record["project_id"] = project_id
    documents = load_documents(DATA_DIR / "documents" / project_id)
    return assess_project(verify_project(record, documents))


def report_check(name, passed, detail=""):
    status = "PASS" if passed else "FAIL"
    suffix = f" - {detail}" if detail else ""
    print(f"[{status}] {name}{suffix}")
    return passed


def check_letter(project_id, report):
    pdf_bytes = build_evidence_letter(report)
    if not report_check(f"{project_id}: letter generated", pdf_bytes is not None):
        return False, ""

    raw_text = extract_pdf_text(pdf_bytes)
    norm_text = normalize_ws(raw_text)

    ok_id = report_check(
        f"{project_id}: contains project ID",
        normalize_ws(project_id) in norm_text,
    )
    ok_subject = report_check(
        f"{project_id}: contains Subject line",
        "Subject:" in norm_text,
    )
    ok_reply_days = report_check(
        f"{project_id}: contains {REPLY_WITHIN_DAYS}-day reply period",
        normalize_ws(f"within {REPLY_WITHIN_DAYS} days") in norm_text,
    )
    ok_disclaimer = report_check(
        f"{project_id}: states not a finding of wrongdoing",
        "not a finding of wrongdoing" in norm_text.lower(),
    )

    requestable = [
        f for f in report["findings"]
        if f.get("reliability_status") in REQUESTABLE_STATUSES
    ]

    expected_fields = [_readable_field(f.get("field")) for f in requestable]
    missing_fields = [fld for fld in expected_fields if normalize_ws(fld) not in norm_text]
    ok_fields = report_check(
        f"{project_id}: contains readable field names",
        len(expected_fields) > 0 and not missing_fields,
        f"missing={missing_fields}" if missing_fields else ", ".join(expected_fields),
    )

    expected_diffs = [
        _format_amount(f.get("difference"))
        for f in requestable
        if _format_amount(f.get("difference"))
    ]
    missing_diffs = [d for d in expected_diffs if normalize_ws(d) not in norm_text]
    ok_diffs = True
    if expected_diffs:
        ok_diffs = report_check(
            f"{project_id}: contains formatted difference amount(s)",
            not missing_diffs,
            f"missing={missing_diffs}" if missing_diffs else ", ".join(expected_diffs),
        )

    expected_files = []
    for f in requestable:
        for src in f.get("sources", []):
            name = src.get("source_file")
            if name and name not in expected_files:
                expected_files.append(name)
    missing_files = [fn for fn in expected_files if normalize_ws(fn) not in norm_text]
    ok_files = report_check(
        f"{project_id}: contains source file names",
        len(expected_files) > 0 and not missing_files,
        f"missing={missing_files}" if missing_files else ", ".join(expected_files),
    )

    ok_agency_tone = report_check(
        f"{project_id}: uses agency-addressed wording (no reviewer phrasing)",
        "ask the implementing agency" not in norm_text.lower()
        and "request the original" not in norm_text.lower(),
    )

    raw_snake_hits = [
        key for key in READABLE_FIELDS
        if re.search(rf"(?<![.\w]){re.escape(key)}(?![.\w])", norm_text)
    ]
    ok_no_raw_fields = report_check(
        f"{project_id}: no raw snake_case field names",
        not raw_snake_hits,
        f"found={raw_snake_hits}" if raw_snake_hits else "",
    )

    money_findings = [
        f for f in requestable
        if isinstance(f.get("field"), str) and (
            f["field"].endswith("_amount")
            or f["field"].endswith("_cost")
            or f["field"] == "expenditure_breakdown"
        )
    ]
    ok_money_sources = True
    if money_findings:
        bare_amounts = []
        checked_lines = 0
        for f in money_findings:
            field_label = re.escape(_readable_field(f.get("field")))
            pattern = (
                rf"\b\d+\.\s+{field_label}\b.*?"
                rf"(?:Disagreeing sources and values|Sources checked):\s*(.+?)"
                rf"(?=\s*(?:What we request from you:|\d+\.\s+[A-Z]|Please send copies))"
            )
            match = re.search(pattern, norm_text)
            if not match:
                bare_amounts.append(f"missing source line for {f.get('field')}")
                continue
            checked_lines += 1
            for entry in match.group(1).split(";"):
                entry = entry.strip()
                if not entry or ":" not in entry:
                    continue
                _, val_part = entry.split(":", 1)
                val_part = val_part.strip()
                if val_part.lower() == "not found":
                    continue
                if re.search(r"\d", val_part) and "Rs." not in val_part:
                    bare_amounts.append(entry)
        ok_money_sources = report_check(
            f"{project_id}: money amounts in sources use 'Rs.' format",
            checked_lines == len(money_findings) and not bare_amounts,
            f"bare={bare_amounts}" if bare_amounts else f"{checked_lines} source line(s) checked",
        )

    found_forbidden = [
        w for w in FORBIDDEN_WORDS
        if re.search(rf"\b{re.escape(w)}\b", norm_text, re.IGNORECASE)
        or w in norm_text.lower()
    ]
    ok_wording = report_check(
        f"{project_id}: no forbidden words ({', '.join(FORBIDDEN_WORDS)})",
        not found_forbidden,
        f"found={found_forbidden}" if found_forbidden else "",
    )

    passed = (
        ok_id and ok_subject and ok_reply_days and ok_disclaimer
        and ok_fields and ok_diffs and ok_files and ok_agency_tone
        and ok_no_raw_fields and ok_money_sources and ok_wording
    )
    return passed, raw_text


def main():
    records = pd.read_csv(DATA_DIR / "project_records.csv", dtype=str)
    records = records.set_index("project_id")

    all_passed = True
    letters = {}

    for pid in ("SYN005", "SYN001"):
        report = run_project(records, pid)
        ok, raw_text = check_letter(pid, report)
        letters[pid] = raw_text
        if not ok:
            all_passed = False

    syn005_report = run_project(records, "SYN005")
    blank_bytes = build_evidence_letter(syn005_report, "")
    blank_norm = normalize_ws(extract_pdf_text(blank_bytes)) if blank_bytes else ""
    if not report_check(
        f"Blank addressee falls back to '{DEFAULT_ADDRESSEE}'",
        blank_bytes is not None and normalize_ws(DEFAULT_ADDRESSEE) in blank_norm,
    ):
        all_passed = False

    syn002_report = run_project(records, "SYN002")
    syn002_letter = build_evidence_letter(syn002_report)
    if not report_check(
        "SYN002: returns None when all findings Supported",
        syn002_letter is None,
    ):
        all_passed = False

    for pid in ("SYN005", "SYN001"):
        print(f"\n--- {pid} LETTER TEXT ---")
        print(letters[pid].strip())

    if not all_passed:
        sys.exit(1)


if __name__ == "__main__":
    main()
