import html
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

STATUS_COLOURS = {
    "Conflicting": "#ef4444",
    "Unreadable": "#64748b",
    "Insufficient Evidence": "#eab308",
    "Supported": "#22c55e",
}

_STATUS_TINTS = {
    "Conflicting": "rgba(239, 68, 68, 0.10)",
    "Unreadable": "rgba(100, 116, 139, 0.10)",
    "Insufficient Evidence": "rgba(234, 179, 8, 0.14)",
    "Supported": "rgba(34, 197, 94, 0.10)",
}

_READABLE_FIELDS = {
    "project_id": "Project ID",
    "sanctioned_amount": "Sanctioned amount",
    "expenditure_amount": "Expenditure amount",
    "location": "Location",
    "sanction_date": "Sanction date",
    "completion_date": "Completion date",
    "bill_date": "Bill date",
    "statement_date": "Statement date",
    "date_order": "Date order",
    "expenditure_breakdown": "Expenditure breakdown",
    "bill_number": "Bill number",
    "sanction_order_document": "Sanction order document",
    "expenditure_statement_document": "Expenditure statement document",
    "bill_document": "Bill document",
    "completion_report_document": "Completion report document",
}

_MONEY_FIELDS = {
    "sanctioned_amount",
    "expenditure_amount",
    "material_cost",
    "labour_cost",
    "other_cost",
    "expenditure_breakdown",
}

DECISIONS = [
    "Accept finding",
    "Request additional evidence",
    "Mark for manual review",
]

CSS = """
<style>
[data-testid="stSidebarNav"] { display: none; }

.stApp {
    color: #1f2421;
    background-color: #f6f5f2;
}

[data-testid="stHeader"] {
    background: transparent;
}

h1, h2, h3, h4,
.side-title,
.case-title,
.folder-title {
    font-family: Georgia, "Times New Roman", Times, serif;
}

h1, h2, h3, h4,
.case-title,
.folder-title {
    color: #1f2421;
}

/* Deep ink-teal sidebar with high-contrast light navigation */
[data-testid="stSidebar"] {
    background-color: #0f3d4a;
    border-right: 1px solid #0a2b34;
}
[data-testid="stSidebar"] > div:first-child {
    background-color: #0f3d4a;
}
[data-testid="stSidebar"] .side-title {
    font-size: 20px;
    font-weight: 700;
    color: #faf7f0;
    margin: 4px 0 2px 0;
}
[data-testid="stSidebar"] .side-sub {
    font-size: 12px;
    color: #cbd8d6;
    margin-bottom: 14px;
}
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"],
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] * {
    color: #eef3f2;
}
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] {
    border-radius: 4px;
    border-left: 3px solid transparent;
    padding-left: 6px;
}
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:hover {
    background-color: rgba(255, 255, 255, 0.10);
}
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][aria-current="page"] {
    background-color: rgba(200, 137, 43, 0.22);
    border-left: 3px solid #c8892b;
}
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][aria-current="page"],
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][aria-current="page"] * {
    color: #ffffff;
    font-weight: 600;
}
[data-testid="stSidebar"] [data-testid="stCaptionContainer"],
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] * {
    color: #cbd8d6;
}
[data-testid="stSidebar"] hr {
    border-color: rgba(255, 255, 255, 0.20);
}
[data-testid="stSidebar"] [data-testid="stSidebarCollapseButton"] button,
[data-testid="stSidebar"] [data-testid="stSidebarCollapseButton"] svg {
    color: #eef3f2;
    fill: #eef3f2;
}

/* Light paper project card inside the dark sidebar keeps dark ink */
.side-box {
    background: #fffdf9;
    color: #1f2421;
    border: 1px solid #d6d0c4;
    border-left: 3px solid #c8892b;
    border-radius: 4px;
    padding: 14px 14px 16px 14px;
    margin-top: 8px;
}
.side-box small {
    color: #57534e;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    font-size: 11px;
}
.side-box b {
    color: #1f2421;
    font-size: 15px;
    font-variant-numeric: lining-nums tabular-nums;
}
.side-stamp-wrap {
    padding: 8px 2px 4px 2px;
}

/* Manila-folder page_header() with brass on tab only */
.folder-header {
    margin: 4px 0 24px 0;
}
.folder-tab {
    display: inline-block;
    background: #f3e9d2;
    color: #5c4318;
    border: 1px solid #d4c39b;
    border-top: 2px solid #c8892b;
    border-bottom: none;
    border-radius: 6px 6px 0 0;
    padding: 3px 12px;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    margin-bottom: -1px;
    position: relative;
    z-index: 1;
}
.folder-body {
    background: #ffffff;
    border: 1px solid #e6e4de;
    border-radius: 0 6px 6px 6px;
    padding: 18px 22px;
    box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);
}
.folder-row {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 14px;
}
.folder-main {
    flex: 1 1 280px;
}
.folder-status {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 6px 4px;
}
.folder-title {
    font-size: 24px;
    font-weight: 700;
    margin: 0 0 6px 0;
    line-height: 1.25;
    font-variant-numeric: lining-nums tabular-nums;
}
.folder-subtitle {
    color: #57534e;
    font-size: 14px;
    margin: 0;
    line-height: 1.5;
    font-variant-numeric: lining-nums tabular-nums;
}

.case-header {
    background: #ffffff;
    border: 1px solid #e6e4de;
    border-radius: 6px;
    padding: 18px 22px;
    margin: 6px 0 24px 0;
    box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 14px;
}
.case-kicker {
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: #57534e;
    margin-bottom: 4px;
}
.case-title {
    font-size: 26px;
    font-weight: 700;
    margin: 0;
    line-height: 1.2;
    font-variant-numeric: lining-nums tabular-nums;
}
.case-status {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 6px 4px;
}
.case-status-label {
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: #57534e;
}

/* Rubber-stamp look: double border, -3deg tilt, non-clipping margins */
.status-stamp {
    display: inline-block;
    padding: 4px 10px;
    border: 3px double #64748b;
    border-radius: 4px;
    background: #fffdf9;
    color: #1f2421;
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 0.03em;
    line-height: 1.35;
    transform: rotate(-3deg);
    transform-origin: center center;
    margin: 4px 3px;
    max-width: 100%;
    box-sizing: border-box;
}

/* Clean white cards with faint border and soft shadow */
[data-testid="stVerticalBlockBorderWrapper"],
[data-testid="stExpander"] {
    background-color: #ffffff;
    border: 1px solid #e6e4de;
    border-radius: 6px;
    box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);
}

[data-testid="stMetric"] {
    background: #ffffff;
    border: 1px solid #e6e4de;
    border-top: 3px solid #0f3d4a;
    border-radius: 6px;
    padding: 16px 18px;
    box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);
}
[data-testid="stColumn"]:nth-child(1) [data-testid="stMetric"] { border-top-color: #ef4444; }
[data-testid="stColumn"]:nth-child(2) [data-testid="stMetric"] { border-top-color: #64748b; }
[data-testid="stColumn"]:nth-child(3) [data-testid="stMetric"] { border-top-color: #eab308; }
[data-testid="stColumn"]:nth-child(4) [data-testid="stMetric"] { border-top-color: #22c55e; }
[data-testid="stMetricLabel"],
[data-testid="stMetricLabel"] * {
    color: #57534e;
    font-variant: small-caps;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    font-size: 12px;
    font-weight: 600;
}
[data-testid="stMetricValue"] {
    color: #1f2421;
    font-family: Georgia, "Times New Roman", Times, serif;
    font-variant-numeric: lining-nums tabular-nums;
}
[data-testid="stDataFrame"] {
    font-variant-numeric: lining-nums tabular-nums;
}

button[kind="primary"], [data-testid="stBaseButton-primary"] {
    background-color: #0f3d4a;
    border-color: #0f3d4a;
    color: #ffffff;
    border-radius: 4px;
}
button[kind="primary"]:hover, [data-testid="stBaseButton-primary"]:hover {
    background-color: #0a2b34;
    border-color: #0a2b34;
    color: #ffffff;
}
button[kind="secondary"], [data-testid="stBaseButton-secondary"],
[data-testid="stDownloadButton"] button {
    border-radius: 4px;
    border: 1px solid #c9c2b4;
    background-color: #fffdf9;
    color: #1f2421;
}

/* Home page Case file cover, step tabs, document cards, scope, and facts */
[data-testid="stVerticalBlockBorderWrapper"]:has(.cover-marker) {
    background-color: #ffffff;
    border: 1px solid #e6e4de;
    border-radius: 6px;
    box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);
    padding: 4px;
}
.cover-tab {
    display: inline-block;
    background: #f3e9d2;
    color: #5c4318;
    border: 1px solid #d4c39b;
    border-top: 2px solid #c8892b;
    border-radius: 4px;
    padding: 2px 10px;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    margin-bottom: 12px;
}
.cover-title {
    font-family: Georgia, "Times New Roman", Times, serif;
    font-size: 28px;
    font-weight: 700;
    color: #1f2421;
    margin: 0 0 8px 0;
    line-height: 1.25;
}
.cover-purpose {
    color: #44403c;
    font-size: 15px;
    line-height: 1.55;
    margin: 0 0 8px 0;
}
.section-kicker {
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: #0f3d4a;
    margin: 26px 0 10px 0;
}
.step-strip {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
    gap: 12px;
    margin-bottom: 22px;
}
.step-tab {
    background: #ffffff;
    border: 1px solid #e6e4de;
    border-radius: 6px;
    padding: 14px 16px;
    box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);
}
.step-num {
    display: inline-block;
    background: #f3e9d2;
    color: #5c4318;
    border: 1px solid #d4c39b;
    border-radius: 3px;
    padding: 1px 7px;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.06em;
    font-variant-numeric: lining-nums tabular-nums;
    margin-bottom: 6px;
}
.step-name {
    font-family: Georgia, "Times New Roman", Times, serif;
    font-size: 16px;
    font-weight: 700;
    color: #1f2421;
    margin-bottom: 4px;
}
.step-desc {
    font-size: 13px;
    color: #57534e;
    line-height: 1.45;
}
.doc-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
    gap: 12px;
    margin-bottom: 24px;
}
.doc-card {
    background: #ffffff;
    border: 1px solid #e6e4de;
    border-radius: 6px;
    padding: 16px 18px;
    box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);
}
.doc-card h4 {
    font-size: 16px;
    font-weight: 700;
    color: #1f2421;
    margin: 0 0 6px 0;
}
.doc-card p {
    font-size: 13px;
    color: #57534e;
    margin: 0;
    line-height: 1.45;
}
.scope-box {
    background: #ffffff;
    border: 1px solid #e6e4de;
    border-radius: 6px;
    padding: 18px 22px;
    margin: 8px 0 22px 0;
    box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);
}
.scope-box h4 {
    font-size: 17px;
    color: #0f3d4a;
    margin: 0 0 8px 0;
}
.scope-box ul {
    margin: 0;
    padding-left: 18px;
    color: #3f3f46;
    font-size: 14px;
    line-height: 1.6;
}
.facts-strip {
    background: #ffffff;
    border: 1px solid #e6e4de;
    border-radius: 6px;
    padding: 14px 20px;
    box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
}
.facts-items {
    display: flex;
    flex-wrap: wrap;
    gap: 20px;
    align-items: baseline;
}
.fact-item {
    font-size: 13px;
    color: #44403c;
    font-variant-numeric: lining-nums tabular-nums;
}
.fact-item strong {
    font-family: Georgia, "Times New Roman", Times, serif;
    font-size: 17px;
    color: #0f3d4a;
    font-variant-numeric: lining-nums tabular-nums;
    margin-right: 4px;
}
.facts-note {
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: #5c4318;
    background: #f3e9d2;
    border: 1px solid #d4c39b;
    border-radius: 3px;
    padding: 3px 8px;
}

/* Results thin horizontal status bar and evidence cards */
.status-bar-wrap {
    margin: 14px 0 22px 0;
}
.status-bar-track {
    display: flex;
    width: 100%;
    height: 10px;
    background: #e9e6de;
    border-radius: 999px;
    overflow: hidden;
}
.status-bar-seg {
    height: 100%;
    min-width: 4px;
}
.status-bar-legend {
    display: flex;
    flex-wrap: wrap;
    gap: 16px;
    margin-top: 8px;
    font-size: 12px;
    color: #44403c;
    font-variant-numeric: lining-nums tabular-nums;
}
.status-bar-item {
    display: inline-flex;
    align-items: center;
    gap: 6px;
}
.status-bar-dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    display: inline-block;
}
.status-bar-count {
    color: #1f2421;
    font-variant-numeric: lining-nums tabular-nums;
}
.ev-card {
    background: #ffffff;
    border: 1px solid #e6e4de;
    border-radius: 6px;
    padding: 18px 22px;
    margin-bottom: 14px;
    box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);
}
.ev-header {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    margin-bottom: 10px;
}
.ev-field {
    font-family: Georgia, "Times New Roman", Times, serif;
    font-size: 18px;
    font-weight: 700;
    color: #1f2421;
}
.ev-diff {
    font-size: 13px;
    color: #44403c;
    margin-bottom: 10px;
    font-variant-numeric: lining-nums tabular-nums;
}
.ev-diff strong {
    color: #1f2421;
}
.ev-sources {
    border: 1px solid #efede8;
    border-radius: 4px;
    overflow: hidden;
    margin-bottom: 10px;
}
.ev-row {
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    justify-content: space-between;
    gap: 10px;
    padding: 8px 12px;
    border-bottom: 1px solid #efede8;
    border-left: 3px solid transparent;
    background: #ffffff;
    font-size: 13px;
    font-variant-numeric: lining-nums tabular-nums;
}
.ev-row:last-child {
    border-bottom: none;
}
.ev-row-differs {
    background: #faf9f6;
}
.ev-src-meta {
    display: inline-flex;
    align-items: baseline;
    gap: 8px;
    color: #44403c;
}
.ev-src-name {
    font-weight: 600;
    color: #1f2421;
}
.ev-page {
    font-size: 12px;
    color: #57534e;
}
.ev-val {
    color: #1f2421;
    text-align: right;
    word-break: break-word;
}
.ev-explanation {
    color: #3f3f46;
    font-size: 14px;
    line-height: 1.5;
    margin: 0 0 10px 0;
}
.ev-note {
    font-size: 13px;
    color: #3f3f46;
    background: #f9f8f5;
    border: 1px solid #ece9e1;
    border-radius: 4px;
    padding: 8px 12px;
    margin-top: 8px;
    line-height: 1.45;
}
.ev-refs {
    font-size: 12px;
    color: #57534e;
    margin-top: 8px;
    line-height: 1.45;
}
.ev-refs ul {
    margin: 4px 0 0 0;
    padding-left: 18px;
}
.ev-sup-row {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    padding: 8px 4px;
    border-bottom: 1px solid #efede8;
    font-size: 13px;
}
.ev-sup-row:last-child {
    border-bottom: none;
}
.ev-sup-field {
    font-weight: 600;
    color: #1f2421;
}
.ev-sup-detail {
    color: #57534e;
    font-size: 12px;
    margin-top: 2px;
}
</style>
"""


def page_header(title, subtitle="", tab_label="CASE FILE", status=None):
    """Render a manila-folder style header with a small tab, serif title, and subtitle."""
    tab_html = html.escape(str(tab_label))
    title_html = html.escape(str(title))
    subtitle_html = (
        " ".join(html.escape(str(subtitle)).splitlines()) if subtitle else ""
    )
    parts = [
        '<div class="folder-header">',
        f'<div class="folder-tab">{tab_html}</div>',
        '<div class="folder-body">',
        '<div class="folder-row">',
        '<div class="folder-main">',
        f'<div class="folder-title">{title_html}</div>',
    ]
    if subtitle_html:
        parts.append(f'<p class="folder-subtitle">{subtitle_html}</p>')
    parts.append("</div>")
    if status is not None:
        parts.append(
            '<div class="folder-status">'
            '<span class="case-status-label">Overall status</span>'
            f"{status_stamp(status)}"
            "</div>"
        )
    parts.extend(["</div>", "</div>", "</div>"])
    st.markdown("\n".join(parts), unsafe_allow_html=True)


def status_stamp(status):
    """Return a tilted rubber-stamp HTML label using existing icons and colours."""
    colour = STATUS_COLOURS.get(status, "#64748b")
    tint = _STATUS_TINTS.get(status, "#fffdf9")
    label = html.escape(STATUS_ICONS.get(status, str(status)))
    return (
        f'<span class="status-stamp" '
        f'style="border-color: {colour}; background-color: {tint};">'
        f"{label}</span>"
    )


def setup():
    """Call this first on every page."""
    st.set_page_config(
        page_title="EvidenceGuard",
        page_icon="🛡️",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    st.markdown(CSS, unsafe_allow_html=True)

    with st.sidebar:
        st.markdown('<div class="side-title">🛡️ EvidenceGuard</div>', unsafe_allow_html=True)
        st.markdown('<div class="side-sub">MPLADS Document Verification</div>', unsafe_allow_html=True)

        st.page_link("app.py", label="Home", icon="🏠")
        st.page_link("pages/0_Upload.py", label="Upload", icon="📤")
        st.page_link("pages/1_Results.py", label="Results", icon="📊")
        st.page_link("pages/2_Decision.py", label="Decision", icon="✅")
        st.page_link("pages/3_Log.py", label="Decision log", icon="🗂️")
        st.page_link("pages/4_Batch.py", label="Batch", icon="📦")

        report = st.session_state.get("report")
        st.divider()
        if report:
            st.markdown(
                f"""<div class="side-box"><small>Current project</small><br>
                <b>{html.escape(str(report['project_id']))}</b><br><br>
                <small>Overall status</small>
                <div class="side-stamp-wrap">{status_stamp(report['overall_status'])}</div></div>""",
                unsafe_allow_html=True,
            )
        else:
            st.caption("No project verified yet.")


def _readable_field(field):
    if not field:
        return "Field"
    key = str(field).strip()
    if key in _READABLE_FIELDS:
        return _READABLE_FIELDS[key]
    return key.replace("_", " ").capitalize()


def _is_money_field(field):
    return field in _MONEY_FIELDS or (
        isinstance(field, str)
        and (field.endswith("_amount") or field.endswith("_cost"))
    )


def _parse_money_number(raw):
    if isinstance(raw, bool):
        return None
    if isinstance(raw, (int, float)):
        return float(raw)
    if isinstance(raw, str):
        cleaned = re.sub(
            r"^(?:rs\.?|inr)\s*", "", raw.strip(), flags=re.IGNORECASE
        )
        cleaned = cleaned.replace(",", "").strip()
        if not cleaned:
            return None
        try:
            return float(cleaned)
        except ValueError:
            return None
    return None


def _format_money_number(num):
    if num.is_integer():
        return f"Rs. {int(num):,}"
    return f"Rs. {num:,.2f}"


def _format_difference(diff, field=None):
    if diff in (None, "", 0):
        return ""
    if _is_money_field(field):
        num = _parse_money_number(diff)
        if num is not None:
            if num == 0:
                return ""
            return _format_money_number(num)
        text = str(diff).strip()
        if text.lower().startswith("rs"):
            return text
        return f"Rs. {text}"
    if isinstance(diff, dict):
        if not diff:
            return ""
        return ", ".join(f"{k}: {v}" for k, v in diff.items())
    return str(diff).strip()


def _format_source_val(value, field=None):
    if value is None or value == "":
        return "not found"
    if isinstance(value, dict):
        if not value:
            return "not found"
        parts = []
        for k, v in value.items():
            key_label = (
                _readable_field(k).lower()
                if str(k) in _READABLE_FIELDS
                else str(k)
            )
            sub_field = str(k) if _is_money_field(str(k)) else field
            parts.append(f"{key_label}: {_format_source_val(v, field=sub_field)}")
        return ", ".join(parts)
    if _is_money_field(field):
        num = _parse_money_number(value)
        if num is not None:
            return _format_money_number(num)
    return str(value)


def status_bar(status_counts):
    """Render a thin horizontal status bar proportional to finding counts."""
    counts = status_counts if isinstance(status_counts, dict) else {}
    items = []
    for status, raw_count in counts.items():
        try:
            count = max(0, int(raw_count or 0))
        except (TypeError, ValueError):
            count = 0
        items.append((str(status), count))

    total = sum(c for _, c in items)
    parts = ['<div class="status-bar-wrap">', '<div class="status-bar-track">']
    if total > 0:
        for status, count in items:
            if count <= 0:
                continue
            colour = STATUS_COLOURS.get(status, "#64748b")
            pct = (count / total) * 100
            title_attr = html.escape(f"{status}: {count}")
            parts.append(
                f'<div class="status-bar-seg" title="{title_attr}" '
                f'style="width: {pct:.2f}%; background-color: {colour};"></div>'
            )
    parts.append("</div>")
    parts.append('<div class="status-bar-legend">')
    for status, count in items:
        colour = STATUS_COLOURS.get(status, "#64748b")
        status_html = html.escape(status)
        parts.append(
            f'<span class="status-bar-item">'
            f'<span class="status-bar-dot" style="background-color: {colour};"></span>'
            f'<span class="status-bar-name">{status_html}:</span>'
            f'<strong class="status-bar-count">{count}</strong>'
            f"</span>"
        )
    parts.extend(["</div>", "</div>"])
    st.markdown("\n".join(parts), unsafe_allow_html=True)


def describe_sources(sources):
    if not isinstance(sources, (list, tuple)):
        return ""
    parts = []
    for source in sources:
        if not isinstance(source, dict):
            parts.append(str(source))
            continue
        page = source.get("page")
        where = source.get("source_file", "unknown")
        if page is not None:
            where += f" (page {page})"
        parts.append(f"{where}: {source.get('value')}")
    return " | ".join(parts)


def describe_references(references):
    if not isinstance(references, (list, tuple)):
        return ""
    parts = []
    for r in references:
        if isinstance(r, dict):
            parts.append(str(r.get("reference", "")))
        else:
            parts.append(str(r))
    return "; ".join(p for p in parts if p)


def findings_table(report):
    rows = []
    findings = report.get("findings") if isinstance(report, dict) else None
    for f in findings or []:
        if not isinstance(f, dict):
            continue
        status = f.get("reliability_status")
        rows.append({
            "Field": f.get("field", ""),
            "Check": f.get("check_type", ""),
            "Status": STATUS_ICONS.get(status, str(status or "")),
            "Explanation": f.get("explanation", ""),
            "Difference": f.get("difference", ""),
            "Suggested evidence": f.get("suggested_evidence", ""),
            "Guideline reference": describe_references(
                f.get("guideline_references") or []
            ),
            "Evidence": describe_sources(f.get("sources") or []),
        })
    return pd.DataFrame(rows)


def _value_key(value):
    """Compare values by their digits, so 'Rs. 1,150,000' and 1150000 match."""
    if value is None:
        return ""
    if isinstance(value, dict):
        return ",".join(
            f"{k}:{_value_key(v)}"
            for k, v in sorted(value.items(), key=lambda kv: str(kv[0]))
        )
    if isinstance(value, float) and value.is_integer():
        text = str(int(value))
    else:
        text = str(value)
    digits = re.sub(r"\D", "", text)
    return digits if digits else text.strip().lower()


def _one_line(text):
    return " ".join(str(text or "").splitlines()).strip()


def _render_evidence_card(finding):
    status = str(finding.get("reliability_status") or "Unreadable")
    status_colour = STATUS_COLOURS.get(status, "#64748b")
    raw_field = finding.get("field")
    field_html = html.escape(_readable_field(raw_field))
    diff_text = _format_difference(finding.get("difference"), field=raw_field)

    parts = [
        '<div class="ev-card">',
        '<div class="ev-header">',
        f'<div class="ev-field">{field_html}</div>',
        status_stamp(status),
        "</div>",
    ]
    if diff_text:
        parts.append(
            f'<div class="ev-diff">Difference: '
            f"<strong>{html.escape(_one_line(diff_text))}</strong></div>"
        )

    raw_sources = finding.get("sources")
    sources = (
        [s for s in raw_sources if isinstance(s, dict)]
        if isinstance(raw_sources, (list, tuple))
        else []
    )
    if sources:
        keys = [_value_key(s.get("value")) for s in sources]
        counts = Counter(keys)
        top_key, top_count = counts.most_common(1)[0] if counts else (None, 0)
        has_majority = (
            bool(top_key) and len(counts) > 1 and top_count > len(keys) / 2
        )

        parts.append('<div class="ev-sources">')
        for s, key in zip(sources, keys):
            src_name = html.escape(_one_line(s.get("source_file") or "unknown"))
            page = s.get("page")
            page_html = (
                f'<span class="ev-page">page {html.escape(str(page))}</span>'
                if page is not None
                else ""
            )
            val_text = html.escape(
                _one_line(_format_source_val(s.get("value"), field=raw_field))
            )
            differs = has_majority and key != top_key
            if differs:
                row_open = (
                    f'<div class="ev-row ev-row-differs" '
                    f'style="border-left-color: {status_colour};">'
                )
                val_span = (
                    f'<span class="ev-val" '
                    f'style="color: {status_colour}; font-weight: 700;">'
                    f"{val_text}</span>"
                )
            else:
                row_open = '<div class="ev-row">'
                val_span = f'<span class="ev-val">{val_text}</span>'
            parts.append(
                f"{row_open}"
                f'<span class="ev-src-meta">'
                f'<span class="ev-src-name">{src_name}</span>'
                f"{page_html}</span>"
                f"{val_span}</div>"
            )
        parts.append("</div>")
    else:
        explanation = _one_line(finding.get("explanation"))
        if explanation:
            parts.append(
                f'<p class="ev-explanation">{html.escape(explanation)}</p>'
            )

    suggested = _one_line(finding.get("suggested_evidence"))
    if suggested:
        parts.append(
            f'<div class="ev-note"><strong>Suggested evidence:</strong> '
            f"{html.escape(suggested)}</div>"
        )

    refs = finding.get("guideline_references")
    if isinstance(refs, (list, tuple)) and refs:
        ref_items = []
        for r in refs:
            if isinstance(r, dict):
                ref_title = _one_line(r.get("reference"))
                ref_summary = _one_line(r.get("summary"))
                if ref_title and ref_summary:
                    text = f"{ref_title}: {ref_summary}"
                else:
                    text = ref_title or ref_summary
            else:
                text = _one_line(r)
            if text:
                ref_items.append(f"<li>{html.escape(text)}</li>")
        if ref_items:
            parts.append('<div class="ev-refs"><strong>Guideline references</strong><ul>')
            parts.extend(ref_items)
            parts.append("</ul></div>")

    parts.append("</div>")
    st.markdown("\n".join(parts), unsafe_allow_html=True)


def evidence_view(report):
    """Render side-by-side evidence cards for non-Supported findings and a collapsed Supported expander."""
    findings = report.get("findings") if isinstance(report, dict) else None
    valid = [f for f in (findings or []) if isinstance(f, dict)]
    attention = [f for f in valid if f.get("reliability_status") != "Supported"]
    supported = [f for f in valid if f.get("reliability_status") == "Supported"]

    if attention:
        st.markdown(
            '<div class="section-kicker">Evidence requiring attention</div>',
            unsafe_allow_html=True,
        )
        for f in attention:
            _render_evidence_card(f)

    with st.expander(f"Supported findings ({len(supported)})", expanded=False):
        if supported:
            rows = []
            for f in supported:
                field_html = html.escape(_readable_field(f.get("field")))
                explanation = _one_line(f.get("explanation"))
                detail_html = (
                    f'<div class="ev-sup-detail">{html.escape(explanation)}</div>'
                    if explanation
                    else ""
                )
                rows.append(
                    '<div class="ev-sup-row">'
                    f'<div><div class="ev-sup-field">{field_html}</div>'
                    f"{detail_html}</div>"
                    f'{status_stamp("Supported")}'
                    "</div>"
                )
            st.markdown("\n".join(rows), unsafe_allow_html=True)
        else:
            st.caption("No supported findings.")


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