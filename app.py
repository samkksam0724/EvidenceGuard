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

st.header("Upload project records and documents")
st.caption(
    "Step 1: upload the project CSV. Step 2: upload the supporting PDFs. "
    "Step 3: choose the project and run the verification."
)

# Step 1 and 2: uploads side by side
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

# Step 3: choose the project and run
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