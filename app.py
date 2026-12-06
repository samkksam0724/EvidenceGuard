import streamlit as st

import ui
from database.database import init_db

ui.setup()
init_db()

with st.container(border=True):
    st.markdown(
        """
        <div class="cover-marker"></div>
        <div class="cover-tab">Case Dossier &middot; EvidenceGuard</div>
        <h2 class="cover-title">Check project documents before you trust them</h2>
        <p class="cover-purpose">
            Cross-check a project record against its sanction order, expenditure
            statement, bill, and completion report in one calm review folder.
        </p>
        """,
        unsafe_allow_html=True,
    )
    if st.button("Start verification →", type="primary"):
        st.switch_page("pages/0_Upload.py")

st.markdown('<div class="section-kicker">Review workflow</div>', unsafe_allow_html=True)
st.markdown(
    """
    <div class="step-strip">
        <div class="step-tab">
            <span class="step-num">01</span>
            <div class="step-name">Upload</div>
            <div class="step-desc">Add the project CSV and supporting PDFs.</div>
        </div>
        <div class="step-tab">
            <span class="step-num">02</span>
            <div class="step-name">Verify</div>
            <div class="step-desc">Cross-check amounts, dates, IDs, and locations.</div>
        </div>
        <div class="step-tab">
            <span class="step-num">03</span>
            <div class="step-name">Review</div>
            <div class="step-desc">Inspect conflicts, unreadable scans, and rules.</div>
        </div>
        <div class="step-tab">
            <span class="step-num">04</span>
            <div class="step-name">Decide</div>
            <div class="step-desc">Record your finding and export the PDF dossier.</div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown('<div class="section-kicker">Documents checked</div>', unsafe_allow_html=True)
st.markdown(
    """
    <div class="doc-grid">
        <div class="doc-card">
            <h4>Sanction order</h4>
            <p>Authorised scope, sanctioned amount, approval date, and project ID.</p>
        </div>
        <div class="doc-card">
            <h4>Expenditure statement</h4>
            <p>Reported spend and totals matched against the sanction and project record.</p>
        </div>
        <div class="doc-card">
            <h4>Bill</h4>
            <p>Billed amounts, vendor details, and invoice dates checked for consistency.</p>
        </div>
        <div class="doc-card">
            <h4>Completion report</h4>
            <p>Completion status, final cost, and location verified against earlier files.</p>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="scope-box">
        <h4>What EvidenceGuard does and does not do</h4>
        <ul>
            <li>Flags inconsistencies and missing evidence across documents for human review.</li>
            <li>Does <strong>not</strong> detect fraud or verify physical work on the ground.</li>
            <li><strong>Supported</strong> means no inconsistency was found in the available checks — it does not prove a document is genuine.</li>
        </ul>
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="facts-strip">
        <div class="facts-items">
            <div class="fact-item"><strong>20</strong> synthetic projects</div>
            <div class="fact-item"><strong>12 of 12</strong> planted errors caught</div>
            <div class="fact-item"><strong>0 of 8</strong> clean projects flagged</div>
        </div>
        <div class="facts-note">Measured on synthetic data only</div>
    </div>
    """,
    unsafe_allow_html=True,
)
