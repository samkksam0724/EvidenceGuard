import streamlit as st

import ui
from database.database import init_db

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

if st.button("Start verification →", type="primary"):
    st.switch_page("pages/0_Upload.py")