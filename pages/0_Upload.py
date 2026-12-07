import pandas as pd
import streamlit as st

import ui
from database.database import init_db
from modules.normalization import normalize_project_id
from modules.pdf_reader import read_uploaded_pdfs
from modules.reliability import assess_project
from modules.verification import verify_project
from sample_extractions import SAMPLE_EXTRACTIONS

DOCUMENT_TYPES = (
    "sanction_order",
    "expenditure_statement",
    "bill",
    "completion_report",
)


def _get_extracted_documents(pdf_files):
    """Extract uploaded PDFs once per (name, size) set and cache in session_state."""
    cache_key = tuple((p.name, p.size) for p in pdf_files)
    if st.session_state.get("extracted_docs_key") != cache_key:
        st.session_state.pop("extracted_docs", None)
        st.session_state.pop("extracted_docs_key", None)
        with st.spinner("Reading documents... scanned pages can take a while"):
            documents = read_uploaded_pdfs(pdf_files)
        st.session_state["extracted_docs_key"] = cache_key
        st.session_state["extracted_docs"] = documents
    return st.session_state["extracted_docs"]


def _render_document_checklist(documents):
    """Show which of the 4 expected document types were uploaded and recognised."""
    by_type = {}
    unrecognised = []
    for doc in documents:
        doc_type = doc.get("document_type")
        source_file = doc.get("source_file", "Unknown")
        if doc_type in DOCUMENT_TYPES:
            by_type.setdefault(doc_type, []).append(source_file)
        else:
            unrecognised.append(source_file)

    with st.container(border=True):
        st.markdown("**Document checklist**")
        cols = st.columns(len(DOCUMENT_TYPES))
        for col, doc_type in zip(cols, DOCUMENT_TYPES):
            files = by_type.get(doc_type, [])
            if files:
                col.markdown(f"✅ `{doc_type}`")
                col.caption(", ".join(files))
            else:
                col.markdown(f"❌ `{doc_type}`")
                col.caption("Not uploaded / not recognised")
        if unrecognised:
            st.caption("Unrecognised file(s): " + ", ".join(unrecognised))


def _find_project_id_mismatches(documents, selected_project_id):
    """Return (source_file, found_project_id) pairs that differ from selected_project_id."""
    expected_id = normalize_project_id(selected_project_id)
    mismatches = []
    for doc in documents:
        source_file = doc.get("source_file", "Unknown")
        found_ids = []
        for item in doc.get("fields", []):
            if item.get("field") == "project_id":
                pid = normalize_project_id(item.get("raw_value"))
                if pid and pid not in found_ids:
                    found_ids.append(pid)
        if not found_ids and doc.get("project_id"):
            pid = normalize_project_id(doc.get("project_id"))
            if pid:
                found_ids.append(pid)

        for pid in found_ids:
            if expected_id and pid != expected_id:
                mismatches.append((source_file, pid))
    return mismatches


ui.setup()
init_db()

ui.page_header(
    "Case intake",
    "Step 1: upload the project CSV. Step 2: upload the supporting PDFs. "
    "Step 3: choose the project and run the verification.",
    "INTAKE",
)

left, right = st.columns(2)
with left:
    with st.container(border=True):
        st.markdown("**1. Project records (CSV)**")
        csv_file = st.file_uploader(
            "Upload Project CSV", type=["csv"], label_visibility="collapsed"
        )
with right:
    with st.container(border=True):
        st.markdown("**2. Supporting documents (PDF)**")
        pdf_files = st.file_uploader(
            "Upload Supporting PDFs",
            type=["pdf"],
            accept_multiple_files=True,
            label_visibility="collapsed",
        )

if not pdf_files:
    st.session_state.pop("extracted_docs", None)
    st.session_state.pop("extracted_docs_key", None)

df = None
if csv_file:
    csv_file.seek(0)
    df = pd.read_csv(csv_file)

    if "project_id" not in df.columns:
        st.error(
            "Invalid project CSV. Please upload the MPLADS project records CSV "
            "containing a project_id column. Rajya Sabha allocation CSVs "
            "must be uploaded on the home page."
        )
        st.stop()

    with st.expander("Project records preview", expanded=False):
        st.dataframe(df, use_container_width=True)


if csv_file and pdf_files:
    st.success(
        f"{len(pdf_files)} document(s) uploaded: "
        + ", ".join(p.name for p in pdf_files)
    )

    with st.container(border=True):
        st.markdown("**3. Verify**")
        pick_col, source_col = st.columns(2)

        with pick_col:
            selected = st.selectbox(
                "Select project to verify",
                df["project_id"].tolist()
            )

        with source_col:
            source = st.radio(
                "Document values come from",
                ["Uploaded PDFs (real extraction)", "Sample data (stand-in)"],
            )

        extracted_documents = None

        if source.startswith("Uploaded"):
            extracted_documents = _get_extracted_documents(pdf_files)
            _render_document_checklist(extracted_documents)

            mismatches = _find_project_id_mismatches(
                extracted_documents, selected
            )
            if mismatches:
                details = ", ".join(
                    f"{name} ({pid})" for name, pid in mismatches
                )
                st.warning(
                    f"Project ID mismatch: selected project is {selected}, "
                    f"but uploaded PDF(s) contain {details}."
                )

        run_clicked = st.button(
            "Run Verification", type="primary", use_container_width=True
        )

    if run_clicked:
        st.session_state["unrecognised"] = []

        if source.startswith("Uploaded"):
            documents = (
                extracted_documents
                if extracted_documents is not None
                else _get_extracted_documents(pdf_files)
            )
            st.session_state["unrecognised"] = [
                d["source_file"]
                for d in documents
                if d["document_type"] is None
            ]
        else:
            documents = SAMPLE_EXTRACTIONS.get(selected)

        if documents is None:
            st.warning(f"No extraction data available yet for {selected}.")
        else:
            record = df[df["project_id"] == selected].iloc[0].to_dict()
            verification = verify_project(record, documents)
            st.session_state["report"] = assess_project(verification)
            st.switch_page("pages/1_Results.py")

else:
    st.info("Upload the project CSV and at least one PDF to continue.")
