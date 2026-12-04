import streamlit as st

import ui
from database.database import init_db, save_decision
from modules.reporting import build_report

ui.setup()
init_db()

report = st.session_state.get("report")

if not report:
    st.info("No results yet. Go to the Upload page and click Run Verification.")
    st.stop()

st.header(f"Reviewer decision for {report['project_id']}")

decision = st.radio("Decision", ui.DECISIONS, index=None)
justification = st.text_area("Justification")

if st.button("Save Decision", type="primary"):
    if decision is None:
        st.warning("Choose a decision before saving.")
    else:
        save_decision(
            report["project_id"],
            report["overall_status"],
            decision,
            justification,
        )
        st.success("Decision saved.")

pdf_bytes = build_report(report, decision, justification)
st.download_button(
    "Download Report (PDF)",
    data=pdf_bytes,
    file_name=f"EvidenceGuard_{report['project_id']}_report.pdf",
    mime="application/pdf",
)

if st.button("View decision log →"):
    st.switch_page("pages/3_Log.py")