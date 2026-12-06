import pandas as pd
import streamlit as st

import ui
from modules.letter import build_evidence_letter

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

ui.page_header(
    "Verification record",
    f"Project ID: {report['project_id']}",
    "CASE FILE",
    status=report["overall_status"],
)

cols = st.columns(4)
for col, (status, count) in zip(cols, report["status_counts"].items()):
    col.metric(status, count)

STATUS_COLOURS = {
    "Conflicting": "#ef4444",
    "Unreadable": "#64748b",
    "Insufficient Evidence": "#eab308",
    "Supported": "#22c55e",
}
chart_data = pd.DataFrame({
    "Status": list(report["status_counts"].keys()),
    "Findings": list(report["status_counts"].values()),
})
st.vega_lite_chart(
    chart_data,
    {
        "mark": {"type": "bar", "cornerRadiusTopLeft": 4, "cornerRadiusTopRight": 4},
        "encoding": {
            "x": {
                "field": "Status", "type": "nominal", "sort": None,
                "axis": {"labelAngle": 0, "title": None},
            },
            "y": {
                "field": "Findings", "type": "quantitative",
                "axis": {"tickMinStep": 1},
            },
            "color": {
                "field": "Status", "type": "nominal", "legend": None,
                "scale": {
                    "domain": list(STATUS_COLOURS.keys()),
                    "range": list(STATUS_COLOURS.values()),
                },
            },
        },
        "height": 260,
    },
    use_container_width=True,
)

st.dataframe(ui.findings_table(report), use_container_width=True)

ui.conflict_view(report)

st.caption(
    "Supported means no inconsistency was detected in the available "
    "checks. It does not prove the project is genuine."
)

st.subheader("Evidence request letter")
addressee = st.text_input("Addressed to", value="The Implementing Agency")
letter_bytes = build_evidence_letter(report, addressee)
if letter_bytes is None:
    st.info("All findings are supported. No evidence request letter is needed.")
else:
    st.download_button(
        "Download evidence request letter (PDF)",
        data=letter_bytes,
        file_name=f"EvidenceGuard_{report['project_id']}_evidence_letter.pdf",
        mime="application/pdf",
    )

if st.button("Next: Reviewer decision →", type="primary"):
    st.switch_page("pages/2_Decision.py")