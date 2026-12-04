import re
from collections import Counter

import pandas as pd
import streamlit as st

from database.database import get_decisions, init_db, save_decision
from modules.pdf_reader import read_uploaded_pdfs
from modules.reliability import assess_project
from modules.reporting import build_report
from modules.verification import verify_project
from sample_extractions import SAMPLE_EXTRACTIONS

STATUS_ICONS = {
    "Supported": "🟢 Supported",
    "Conflicting": "🔴 Conflicting",
    "Insufficient Evidence": "🟡 Insufficient Evidence",
    "Unreadable": "⚪ Unreadable",
}

DECISIONS = [
    "Accept finding",
    "Request additional evidence",
    "Mark for manual review",
]


def describe_sources(sources):
    parts = []
    for source in sources:
        page = source.get("page")
        where = source.get("source_file", "unknown")
        if page is not None:
            where += f" (page {page})"
        parts.append(f"{where}: {source.get('value')}")
    return " | ".join(parts)


def describe_references(references):
    return "; ".join(r["reference"] for r in references)


def findings_table(report):
    rows = []
    for f in report["findings"]:
        rows.append({
            "Field": f["field"],
            "Check": f["check_type"],
            "Status": STATUS_ICONS[f["reliability_status"]],
            "Explanation": f["explanation"],
            "Difference": f.get("difference", ""),
            "Suggested evidence": f.get("suggested_evidence", ""),
            "Guideline reference": describe_references(
                f.get("guideline_references", [])
            ),
            "Evidence": describe_sources(f.get("sources", [])),
        })
    return pd.DataFrame(rows)


def _value_key(value):
    """Compare values by their digits, so 'Rs. 1,150,000' and 1150000 match."""
    digits = re.sub(r"\D", "", str(value))
    return digits if digits else str(value).strip().lower()


def conflict_view(report):
    conflicts = [
        f for f in report["findings"]
        if f["reliability_status"] == "Conflicting"
    ]
    if not conflicts:
        return

    st.subheader("Conflicting values side by side")
    for f in conflicts:
        sources = f.get("sources", [])
        keys = [_value_key(s.get("value")) for s in sources]
        counts = Counter(keys)
        top_key, top_count = counts.most_common(1)[0] if counts else (None, 0)
        has_majority = top_count > len(sources) / 2

        rows = []
        for s, key in zip(sources, keys):
            if has_majority:
                flag = "✅ agrees with majority" if key == top_key else "⚠️ differs"
            else:
                flag = "❓ no majority"
            rows.append({
                "Source": s.get("source_file", "unknown"),
                "Page": s.get("page") if s.get("page") is not None else "-",
                "Value": str(s.get("value")),
                "Comparison": flag,
            })

        with st.expander(
            f"{f['field']}: difference {f.get('difference', '')}", expanded=True
        ):
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
            if f.get("suggested_evidence"):
                st.info(f["suggested_evidence"])

            references = f.get("guideline_references", [])
            if references:
                st.markdown("**Related guideline provisions**")
                for r in references:
                    st.caption(f"{r['reference']}: {r['summary']}")


st.set_page_config(page_title="EvidenceGuard", layout="wide")
init_db()

st.title("EvidenceGuard")
st.subheader("MPLADS Document Verification Assistant")
st.write("Upload project records and supporting documents.")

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

    st.write("Uploaded documents:")
    for pdf in pdf_files:
        st.write(pdf.name)

    selected = st.selectbox("Select project to verify", df["project_id"].tolist())

    source = st.radio(
        "Document values come from",
        ["Uploaded PDFs (real extraction)", "Sample data (stand-in)"],
    )

    if st.button("Run Verification"):
        if source.startswith("Uploaded"):
            documents = read_uploaded_pdfs(pdf_files)
            unknown = [
                d["source_file"] for d in documents if d["document_type"] is None
            ]
            if unknown:
                st.warning(
                    "Document type not recognised for: " + ", ".join(unknown)
                    + ". Name files like sanction_order.pdf, "
                    "expenditure_statement.pdf, bill.pdf or completion_report.pdf."
                )
        else:
            documents = SAMPLE_EXTRACTIONS.get(selected)

        if documents is None:
            st.warning(f"No extraction data available yet for {selected}.")
        else:
            record = df[df["project_id"] == selected].iloc[0].to_dict()
            verification = verify_project(record, documents)
            st.session_state["report"] = assess_project(verification)

report = st.session_state.get("report")

if report:
    st.divider()
    st.header(f"Results for {report['project_id']}")

    st.markdown(f"### Overall: {STATUS_ICONS[report['overall_status']]}")

    cols = st.columns(4)
    for col, (status, count) in zip(cols, report["status_counts"].items()):
        col.metric(status, count)

    st.dataframe(findings_table(report), use_container_width=True)

    conflict_view(report)

    st.caption(
        "Supported means no inconsistency was detected in the available "
        "checks. It does not prove the project is genuine."
    )

    st.divider()
    st.header("Reviewer decision")

    decision = st.radio("Decision", DECISIONS, index=None)
    justification = st.text_area("Justification")

    if st.button("Save Decision"):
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

saved = get_decisions()
if saved:
    st.divider()
    st.subheader("Decision log")
    st.dataframe(pd.DataFrame(saved), use_container_width=True)