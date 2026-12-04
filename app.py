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

csv_file = st.file_uploader("Upload Project CSV", type=["csv"])
pdf_files = st.file_uploader(
    "Upload Supporting PDFs",
    type=["pdf"],
    accept_multiple_files=True,
)

df = None
if csv_file:
    csv_file.seek(0)
    df = pd.read_csv(csv_file)
    st.write("Project records preview:")
    st.dataframe(df, use_container_width=True)

if csv_file and pdf_files:
    st.success("Documents uploaded successfully!")
    st.write("Uploaded documents: " + ", ".join(p.name for p in pdf_files))

    selected = st.selectbox("Select project to verify", df["project_id"].tolist())

    source = st.radio(
        "Document values come from",
        ["Uploaded PDFs (real extraction)", "Sample data (stand-in)"],
    )

    if st.button("Run Verification", type="primary"):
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