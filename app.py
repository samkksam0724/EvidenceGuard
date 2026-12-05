import pandas as pd
import streamlit as st

import ui
from database.database import init_db
from modules.pdf_reader import read_uploaded_pdfs
from modules.reliability import assess_project
from modules.verification import verify_project
from sample_extractions import SAMPLE_EXTRACTIONS

ui.setup()
init_db()

HERO_CSS = """
<style>
.hero { background: #ffffff; border-radius: 16px; padding: 30px 34px;
        margin-bottom: 18px; box-shadow: 0 2px 10px rgba(15,23,42,.08);
        border-left: 8px solid #2563eb; }
.hero h2 { margin: 0 0 8px 0; padding: 0; color: #0f172a; font-size: 30px; }
.hero p { margin: 0; color: #475569; font-size: 16px; line-height: 1.6; }
.feature { background: #ffffff; border-radius: 14px; padding: 20px;
           box-shadow: 0 2px 8px rgba(15,23,42,.08); height: 100%; }
.feature .icon { font-size: 28px; }
.feature h4 { margin: 8px 0 6px 0; padding: 0; color: #1e3a8a; }
.feature p { margin: 0; color: #475569; font-size: 14px; line-height: 1.5; }
.trust { color: #64748b; font-size: 13px; margin: 14px 0 22px 0; }
</style>
"""
st.markdown(HERO_CSS, unsafe_allow_html=True)

# ---------- Welcome section ----------
st.markdown(
    """
    <div class="hero">
        <h2>Check project documents before you trust them</h2>
        <p>EvidenceGuard compares a project record with its sanction order,
        expenditure statement, bill and completion report. It flags what
        does not agree and tells you what evidence to ask for next.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

f1, f2, f3 = st.columns(3)
f1.markdown(
    """<div class="feature"><div class="icon">📄</div>
    <h4>1. Read the documents</h4>
    <p>Text and scanned PDFs are read automatically. Poor scans are marked
    Unreadable instead of being guessed.</p></div>""",
    unsafe_allow_html=True,
)
f2.markdown(
    """<div class="feature"><div class="icon">🔍</div>
    <h4>2. Cross-check the values</h4>
    <p>Amounts, dates, locations and project IDs are compared across every
    document and the project record.</p></div>""",
    unsafe_allow_html=True,
)
f3.markdown(
    """<div class="feature"><div class="icon">✅</div>
    <h4>3. Review and decide</h4>
    <p>See related MPLADS guideline paragraphs, record your decision and
    download a PDF report.</p></div>""",
    unsafe_allow_html=True,
)

st.markdown(
    '<div class="trust">Supported means no inconsistency was found in the '
    "available checks. It does not prove a project is genuine.</div>",
    unsafe_allow_html=True,
)

# ---------- Upload ----------
st.header("Start a verification")
st.caption(
    "Step 1: upload the project CSV. Step 2: upload the supporting PDFs. "
    "Step 3: choose the project and run the verification."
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

df = None
if csv_file:
    csv_file.seek(0)
    df = pd.read_csv(csv_file)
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
                "Select project to verify", df["project_id"].tolist()
            )
        with source_col:
            source = st.radio(
                "Document values come from",
                ["Uploaded PDFs (real extraction)", "Sample data (stand-in)"],
            )

        run_clicked = st.button(
            "Run Verification", type="primary", use_container_width=True
        )

    if run_clicked:
        st.session_state["unrecognised"] = []

        if source.startswith("Uploaded"):
            with st.spinner("Reading documents... scanned pages can take a while"):
                documents = read_uploaded_pdfs(pdf_files)
            st.session_state["unrecognised"] = [
                d["source_file"] for d in documents if d["document_type"] is None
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