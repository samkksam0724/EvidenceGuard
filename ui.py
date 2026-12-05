import re
from collections import Counter

import pandas as pd
import streamlit as st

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

CSS = """
<style>
[data-testid="stSidebar"], [data-testid="stSidebarNav"],
[data-testid="collapsedControl"] { display: none; }

.banner {
    background: linear-gradient(90deg, #1e3a8a, #2563eb);
    padding: 22px 28px; border-radius: 12px; margin-bottom: 14px;
}
.banner h1 { color: white; margin: 0; padding: 0; }
.banner p { color: #dbeafe; margin: 4px 0 0 0; }

[data-testid="stMetric"] {
    background: #ffffff; border-radius: 12px; padding: 14px;
    border-top: 6px solid #94a3b8; box-shadow: 0 2px 8px rgba(15,23,42,.10);
}
[data-testid="stColumn"]:nth-child(1) [data-testid="stMetric"] { border-top-color: #ef4444; }
[data-testid="stColumn"]:nth-child(2) [data-testid="stMetric"] { border-top-color: #64748b; }
[data-testid="stColumn"]:nth-child(3) [data-testid="stMetric"] { border-top-color: #eab308; }
[data-testid="stColumn"]:nth-child(4) [data-testid="stMetric"] { border-top-color: #22c55e; }
[data-testid="stMetricValue"], [data-testid="stMetricLabel"],
[data-testid="stMetricLabel"] * { color: #0f172a; }

button[kind="primary"] { background-color: #2563eb; border-color: #2563eb; }
</style>
"""


def setup():
    """Call this first on every page."""
    st.set_page_config(page_title="EvidenceGuard", page_icon="🛡️", layout="wide")
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown(
        """
        <div class="banner">
            <h1>🛡️ EvidenceGuard</h1>
            <p>MPLADS Document Verification Assistant</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    cols = st.columns(4)
    cols[0].page_link("app.py", label="📤 Upload")
    cols[1].page_link("pages/1_Results.py", label="📊 Results")
    cols[2].page_link("pages/2_Decision.py", label="✅ Decision")
    cols[3].page_link("pages/3_Log.py", label="🗂️ Decision log")
    st.divider()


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