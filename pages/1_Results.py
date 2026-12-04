import pandas as pd
import streamlit as st

import ui

ui.setup()

report = st.session_state.get("report")

if not report:
    st.info("No results yet. Go to the Upload page and click Run Verification.")
    st.stop()

unrecognised = st.session_state.get("unrecognised", [])
if unrecognised:
    st.warning(
        "Document type not recognised for: " + ", ".join(unrecognised)
        + ". Name files like sanction_order.pdf, expenditure_statement.pdf, "
        "bill.pdf or completion_report.pdf."
    )

st.header(f"Results for {report['project_id']}")
st.markdown(f"### Overall: {ui.STATUS_ICONS[report['overall_status']]}")

cols = st.columns(4)
for col, (status, count) in zip(cols, report["status_counts"].items()):
    col.metric(status, count)

chart_data = pd.DataFrame(
    {"Findings": list(report["status_counts"].values())},
    index=list(report["status_counts"].keys()),
)
st.bar_chart(chart_data)

st.dataframe(ui.findings_table(report), use_container_width=True)

ui.conflict_view(report)

st.caption(
    "Supported means no inconsistency was detected in the available "
    "checks. It does not prove the project is genuine."
)

if st.button("Next: Reviewer decision →", type="primary"):
    st.switch_page("pages/2_Decision.py")