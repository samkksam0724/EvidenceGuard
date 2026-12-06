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

ui.page_header(
    "Reviewer decision",
    f"Record your decision and download the PDF report for {report['project_id']}.",
    "DECISION",
)

# Summary of the project being reviewed
with st.container(border=True):
    left, right = st.columns(2)
    left.caption("Project")
    left.markdown(f"### {report['project_id']}")
    right.caption("Overall status")
    right.markdown(f"### {ui.STATUS_ICONS[report['overall_status']]}")

# Decision form
with st.container(border=True):
    decision = st.radio("Your decision", ui.DECISIONS, index=None)
    justification = st.text_area(
        "Justification",
        placeholder="Explain why you chose this decision...",
    )

    pdf_bytes = build_report(report, decision, justification)

    save_col, pdf_col, log_col = st.columns(3)

    with save_col:
        save_clicked = st.button(
            "Save Decision", type="primary", use_container_width=True
        )
    with pdf_col:
        st.download_button(
            "Download Report (PDF)",
            data=pdf_bytes,
            file_name=f"EvidenceGuard_{report['project_id']}_report.pdf",
            mime="application/pdf",
            use_container_width=True,
        )
    with log_col:
        log_clicked = st.button("View decision log →", use_container_width=True)

    if save_clicked:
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

    if log_clicked:
        st.switch_page("pages/3_Log.py")