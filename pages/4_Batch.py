from pathlib import Path

import pandas as pd
import pytesseract
import streamlit as st

# Importing pdf_reader configures Tesseract for scanned/damaged PDFs.
import modules.pdf_reader  # noqa: F401
import ui
from modules.duplicates import extract_bill_records, find_duplicate_bills
from modules.extraction import process_document
from modules.reliability import (
    STATUS_CONFLICTING,
    STATUS_INSUFFICIENT,
    STATUS_SUPPORTED,
    STATUS_UNREADABLE,
    assess_project,
)
from modules.verification import verify_project

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "synthetic_eval"
CSV_PATH = DATA_DIR / "project_records.csv"
DOCS_DIR = DATA_DIR / "documents"

# Matches the exact status colour palette used in pages/1_Results.py.
STATUS_COLOURS = {
    STATUS_CONFLICTING: "#ef4444",
    STATUS_UNREADABLE: "#64748b",
    STATUS_INSUFFICIENT: "#eab308",
    STATUS_SUPPORTED: "#22c55e",
}

RISK_WEIGHTS = {
    STATUS_CONFLICTING: 35,
    STATUS_UNREADABLE: 20,
    STATUS_INSUFFICIENT: 10,
}


def compute_risk_score(status_counts):
    """
    Calculate a 0-100 project risk score from finding status counts.

    Weights reflect severity in modules/reliability.py:
      - Conflicting finding: +35 points
      - Unreadable finding: +20 points
      - Insufficient Evidence finding: +10 points
      - Supported finding: 0 points
    Total is capped at 100.
    """
    raw_score = (
        RISK_WEIGHTS[STATUS_CONFLICTING] * status_counts.get(STATUS_CONFLICTING, 0)
        + RISK_WEIGHTS[STATUS_UNREADABLE] * status_counts.get(STATUS_UNREADABLE, 0)
        + RISK_WEIGHTS[STATUS_INSUFFICIENT] * status_counts.get(STATUS_INSUFFICIENT, 0)
    )
    return min(100, raw_score)


def _load_project_documents(project_dir):
    """
    Load and extract all PDFs in one project folder, matching
    evaluation/run_evaluation.py.

    Returns (documents, pdf_count, folder_exists).
    """
    if not project_dir.is_dir():
        return [], 0, False

    pdf_paths = sorted(project_dir.glob("*.pdf"))
    documents = []
    for pdf_path in pdf_paths:
        try:
            document = process_document(str(pdf_path))
        except pytesseract.pytesseract.TesseractNotFoundError as error:
            raise RuntimeError(
                "Tesseract OCR was not found. Install Tesseract OCR "
                "or add its installation directory to your system PATH."
            ) from error
        document["source_file"] = pdf_path.name
        documents.append(document)

    return documents, len(pdf_paths), True


def _run_batch(records_df, bill_records=None):
    """Run verification and reliability assessment across every project row."""
    total = len(records_df)
    progress_bar = st.progress(0)
    status_text = st.empty()

    rows = []
    for idx, (_, row) in enumerate(records_df.iterrows(), start=1):
        record = row.to_dict()
        project_id = str(record.get("project_id", "")).strip()
        status_text.caption(f"Verifying {project_id} ({idx}/{total})...")

        documents, pdf_count, folder_exists = _load_project_documents(
            DOCS_DIR / project_id
        )
        if bill_records is not None:
            bill_records.extend(extract_bill_records(project_id, documents))
        verification = verify_project(record, documents)
        report = assess_project(verification)

        counts = report["status_counts"]
        overall = report["overall_status"]
        docs_label = str(pdf_count) if folder_exists else "Folder missing (0)"

        rows.append(
            {
                "Project ID": report["project_id"] or project_id,
                "Overall Status": ui.STATUS_ICONS[overall],
                "_raw_status": overall,
                "Documents found": docs_label,
                "Conflicting": counts[STATUS_CONFLICTING],
                "Insufficient Evidence": counts[STATUS_INSUFFICIENT],
                "Unreadable": counts[STATUS_UNREADABLE],
                "Risk Score": compute_risk_score(counts),
            }
        )
        progress_bar.progress(idx / total)

    status_text.caption(f"Completed batch verification for {total} project(s).")

    results_df = pd.DataFrame(rows)
    results_df = results_df.sort_values(
        by=["Risk Score", "Project ID"],
        ascending=[False, True],
    ).reset_index(drop=True)
    return results_df


ui.setup()

ui.page_header(
    "Batch review",
    "Evaluate the verification engine across 20 synthetic project dossiers "
    "designed to test supported, conflicting, and insufficient-evidence cases.",
    "BATCH",
)

if not DATA_DIR.is_dir():
    st.warning(
        f"Batch data folder not found: `{DATA_DIR}`. "
        "Add the synthetic_eval data folder and reload this page."
    )
    st.stop()

if not CSV_PATH.is_file():
    st.warning(
        f"Project records CSV not found: `{CSV_PATH}`. "
        "Ensure project_records.csv exists in data/synthetic_eval/."
    )
    st.stop()

if not DOCS_DIR.is_dir():
    st.warning(
        f"Documents folder not found: `{DOCS_DIR}`. "
        "Ensure documents/ exists inside data/synthetic_eval/."
    )
    st.stop()

try:
    records_df = pd.read_csv(CSV_PATH, dtype=str)
except Exception as error:
    st.error(f"Could not read `{CSV_PATH.name}`: {error}")
    st.stop()

if records_df.empty or "project_id" not in records_df.columns:
    st.warning(
        "`project_records.csv` is empty or missing the required `project_id` column."
    )
    st.stop()

st.info(
    "**Risk score formula (0–100):** "
    f"Conflicting = +{RISK_WEIGHTS[STATUS_CONFLICTING]} pts each, "
    f"Unreadable = +{RISK_WEIGHTS[STATUS_UNREADABLE]} pts each, "
    f"Insufficient Evidence = +{RISK_WEIGHTS[STATUS_INSUFFICIENT]} pts each, "
    "Supported = 0 pts (capped at 100)."
)

if st.button("Run batch verification", type="primary"):
    try:
        bill_records = []
        st.session_state["batch_results"] = _run_batch(
            records_df, bill_records=bill_records
        )
        st.session_state["batch_duplicates"] = find_duplicate_bills(bill_records)
    except RuntimeError as error:
        st.error(str(error))

batch_df = st.session_state.get("batch_results")

if batch_df is not None and not batch_df.empty:
    status_counts = (
        batch_df["_raw_status"]
        .value_counts()
        .reindex(list(STATUS_COLOURS.keys()), fill_value=0)
    )
    chart_data = pd.DataFrame(
        {
            "Status": list(status_counts.index),
            "Projects": list(status_counts.values),
        }
    )

    with st.container(border=True):
        st.subheader("Projects by overall status")
        st.vega_lite_chart(
            chart_data,
            {
                "background": "transparent",
                "mark": {
                    "type": "bar",
                    "cornerRadiusTopLeft": 6,
                    "cornerRadiusTopRight": 6,
                    "width": {"band": 0.48},
                },
                "encoding": {
                    "x": {
                        "field": "Status",
                        "type": "nominal",
                        "sort": None,
                        "axis": {"labelAngle": 0, "title": None, "labelPadding": 8},
                    },
                    "y": {
                        "field": "Projects",
                        "type": "quantitative",
                        "axis": {"tickMinStep": 1, "gridDash": [3, 3]},
                    },
                    "color": {
                        "field": "Status",
                        "type": "nominal",
                        "legend": None,
                        "scale": {
                            "domain": list(STATUS_COLOURS.keys()),
                            "range": list(STATUS_COLOURS.values()),
                        },
                    },
                    "tooltip": [
                        {"field": "Status", "type": "nominal"},
                        {"field": "Projects", "type": "quantitative"},
                    ],
                },
                "config": {
                    "view": {"stroke": "transparent"},
                    "axis": {
                        "labelColor": "#44403c",
                        "titleColor": "#57534e",
                        "labelFontSize": 12,
                        "gridColor": "#efede8",
                        "domainColor": "#d6d0c4",
                        "tickColor": "#d6d0c4",
                    },
                },
                "height": 260,
            },
            use_container_width=True,
        )

    display_df = batch_df.drop(columns=["_raw_status"])
    st.subheader("Batch results (sorted by risk score)")
    st.dataframe(display_df, use_container_width=True, hide_index=True)

    csv_bytes = display_df.to_csv(index=False).encode("utf-8-sig")
    st.download_button(
        label="Download results (CSV)",
        data=csv_bytes,
        file_name="batch_verification_results.csv",
        mime="text/csv",
    )

    st.subheader("Possible duplicate bills")
    duplicates = st.session_state.get("batch_duplicates", [])
    if duplicates:
        st.warning(
            "Possible duplicate bills detected across projects "
            "(possible duplicate, needs review)."
        )
        dup_df = pd.DataFrame(duplicates).rename(
            columns={
                "project_a": "Project A",
                "project_b": "Project B",
                "reason": "Reason",
            }
        )
        st.dataframe(dup_df, use_container_width=True, hide_index=True)
    else:
        st.success("No possible duplicate bills found across projects.")
