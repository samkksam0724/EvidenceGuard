
import pandas as pd
import streamlit as st

import ui
from database.database import get_decisions, init_db
from modules.rajya_sabha_verification import verify_mp_allocations
from modules.reliability import assess_project
show_home = st.session_state.get("show_home", False)
ui.setup(show_sidebar=show_home)
init_db()


# --------------------------------------------------
# WELCOME SCREEN
# --------------------------------------------------

if not show_home:
    _, center_col, _ = st.columns([1, 2.2, 1])

    with center_col:
        with st.container(border=True, key="welcome_card"):
            st.markdown(
                f"""
                <div class="welcome-marker"></div>
                <div class="welcome-top-accent"></div>
                <div class="welcome-logo">{ui.shield_svg(size=82, uid="welcome")}</div>
                <h1 class="welcome-title">EvidenceGuard</h1>
                <div class="welcome-subtitle">MPLADS Document Verification System</div>
                <div class="welcome-divider"></div>
                <p class="welcome-tagline">Verify the evidence. Strengthen accountability.</p>
                """,
                unsafe_allow_html=True,
            )

            _, btn_col, _ = st.columns([1, 1.6, 1])

            with btn_col:
                if st.button(
                    "Get Started",
                    type="primary",
                    icon=":material/arrow_forward:",
                    use_container_width=True,
                ):
                    st.session_state["show_home"] = True
                    st.rerun()

    st.stop()

<<<<<<< HEAD
=======

# --------------------------------------------------
# AUDIT METRICS
# --------------------------------------------------

def _collect_audit_metrics(decisions):
    """Derive unique project review counts from saved decisions and session state."""

    project_statuses = {}

    for row in decisions or []:
        if not isinstance(row, dict):
            continue

        pid = str(row.get("project_id") or "").strip()
        status = str(row.get("overall_status") or "").strip()

        if pid and pid not in project_statuses:
            project_statuses[pid] = status

    batch_df = st.session_state.get("batch_results")

    if isinstance(batch_df, pd.DataFrame) and not batch_df.empty:
        for _, row in batch_df.iterrows():
            pid = str(row.get("Project ID") or "").strip()
            status = str(row.get("_raw_status") or "").strip()

            if pid and status:
                project_statuses[pid] = status

    report = st.session_state.get("report")

    if isinstance(report, dict):
        pid = str(report.get("project_id") or "").strip()
        status = str(report.get("overall_status") or "").strip()

        if pid and status:
            project_statuses[pid] = status

    statuses = list(project_statuses.values())

    return {
        "reviewed": len(project_statuses),
        "supported": sum(1 for s in statuses if s == "Supported"),
        "conflicting": sum(1 for s in statuses if s == "Conflicting"),
        "insufficient": sum(
            1 for s in statuses if s == "Insufficient Evidence"
        ),
    }


metrics = _collect_audit_metrics(get_decisions())


# --------------------------------------------------
# DASHBOARD HEADER
# --------------------------------------------------

>>>>>>> 27f6a78 (Refine dashboard and batch verification workflow)
with st.container(border=True, key="cover_card"):
    st.markdown(
        """
        <div class="cover-marker"></div>
        <div class="cover-tab">MPLADS Audit Workspace &middot; EvidenceGuard</div>
        <h1 class="cover-title">Your Project Audit Command Centre</h1>
        <p class="cover-purpose">
            Monitor, verify and review MPLADS project documentation through one unified platform.
        </p>
        """,
        unsafe_allow_html=True,
    )

    cta_col, batch_col, _ = st.columns([1.15, 1.05, 2.3])

    with cta_col:
        if st.button(
            "Start verification →",
            type="primary",
            use_container_width=True,
        ):
            st.switch_page("pages/0_Upload.py")

    with batch_col:
        if st.button(
            "Batch review",
            type="secondary",
            icon=":material/inventory_2:",
            use_container_width=True,
        ):
            st.switch_page("pages/4_Batch.py")


# --------------------------------------------------
# RAJYA SABHA MP ALLOCATION VERIFICATION
# --------------------------------------------------

st.markdown("## Rajya Sabha MPLADS Overview")

st.markdown(
    "Upload the official Rajya Sabha MP allocation CSV to verify its records."
)

uploaded_mp_file = st.file_uploader(
    "Upload Rajya Sabha allocation CSV",
    type=["csv"],
    key="rajya_sabha_upload",
)


if uploaded_mp_file is None:

    st.info(
        "Upload a Rajya Sabha allocation CSV to begin verification. "
        "The verification results will appear here after upload."
    )

else:

    st.success(f"Uploaded: {uploaded_mp_file.name}")

    try:
        uploaded_mp_file.seek(0)

        mp_df = pd.read_csv(
            uploaded_mp_file,
            encoding="utf-8-sig",
        )

        # Run verification only on the uploaded CSV.
        verification_result = verify_mp_allocations(mp_df)
        assessed_result = assess_project(verification_result)

        # Separate MP records from the Grand Total row.
        serial_numbers = pd.to_numeric(
            mp_df["Sr. No."],
            errors="coerce",
        )

        mp_records = mp_df[serial_numbers.notna()].copy()

        # Calculate allocation total in crore.
        calculated_total = verification_result["calculated_total"]
        total_crore = float(calculated_total) / 10000000

        # Main metrics.
        col1, col2, col3 = st.columns(3)

        col1.metric(
            "MP Records",
            verification_result["record_count"],
        )

        col2.metric(
            "Total Allocated",
            f"₹{total_crore:,.2f} Cr",
        )

        col3.metric(
            "Missing Amounts",
            verification_result["missing_amounts"],
        )

        # Reliability assessment.
        st.markdown("### Allocation Data Reliability")

        st.write(
            f"**Overall Status: {assessed_result['overall_status']}**"
        )

        status_cols = st.columns(4)

        status_names = [
            "Supported",
            "Conflicting",
            "Insufficient Evidence",
            "Unreadable",
        ]

        for index, status in enumerate(status_names):
            status_cols[index].metric(
                status,
                assessed_result["status_counts"][status],
            )

        # Verification findings.
        st.markdown("### Verification Findings")

        findings_df = pd.DataFrame([
            {
                "Field": finding["field"],
                "Check": finding["check_type"],
                "Status": finding["reliability_status"],
                "Explanation": finding["explanation"],
                "Suggested Evidence": finding["suggested_evidence"],
            }
            for finding in assessed_result["findings"]
        ])

        st.dataframe(
            findings_df,
            use_container_width=True,
            hide_index=True,
        )

        # Uploaded MP records.
        with st.expander("View Rajya Sabha MP allocation records"):

            st.caption(f"{len(mp_records)} MP records loaded")

            display_df = mp_records.rename(columns={
                "Sr. No.": "Serial No.",
                "Hon'ble Members of Parliaments": "MP Name",
                "Allocated AMOUNT ( ₹ )": "Allocated Amount (₹)",
            })

            st.dataframe(
                display_df,
                use_container_width=True,
                hide_index=True,
            )

    except (
        ValueError,
        KeyError,
        UnicodeDecodeError,
        pd.errors.ParserError,
    ) as e:

        st.error(f"Unable to verify this CSV: {e}")

        st.info(
            "Please upload a CSV containing the required Rajya Sabha "
            "columns and a published Grand Total row."
        )


<<<<<<< HEAD
st.markdown('<div class="section-kicker">Review workflow</div>', unsafe_allow_html=True)
=======
# --------------------------------------------------
# AUDIT OVERVIEW
# --------------------------------------------------

st.markdown(
    '<div class="section-kicker">Audit overview</div>',
    unsafe_allow_html=True,
)

st.markdown(
    f"""
    <div class="kpi-grid">
        <div class="kpi-card kpi-card-reviewed">
            <div class="kpi-top">
                <span class="kpi-label">Projects Reviewed</span>
                <span class="kpi-icon" aria-hidden="true">
                    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>
                </span>
            </div>
            <div class="kpi-value">{metrics["reviewed"]}</div>
            <div class="kpi-sub">Unique project dossiers evaluated</div>
        </div>
        <div class="kpi-card kpi-card-supported">
            <div class="kpi-top">
                <span class="kpi-label">Supported Projects</span>
                <span class="kpi-icon" aria-hidden="true">
                    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>
                </span>
            </div>
            <div class="kpi-value">{metrics["supported"]}</div>
            <div class="kpi-sub">Consistent across available checks</div>
        </div>
        <div class="kpi-card kpi-card-conflicting">
            <div class="kpi-top">
                <span class="kpi-label">Conflicting Projects</span>
                <span class="kpi-icon" aria-hidden="true">
                    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>
                </span>
            </div>
            <div class="kpi-value">{metrics["conflicting"]}</div>
            <div class="kpi-sub">Discrepancies flagged for review</div>
        </div>
        <div class="kpi-card kpi-card-insufficient">
            <div class="kpi-top">
                <span class="kpi-label">Insufficient Evidence</span>
                <span class="kpi-icon" aria-hidden="true">
                    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>
                </span>
            </div>
            <div class="kpi-value">{metrics["insufficient"]}</div>
            <div class="kpi-sub">Missing or incomplete documentation</div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)


# --------------------------------------------------
# REVIEW WORKFLOW
# --------------------------------------------------

st.markdown(
    '<div class="section-kicker">Review workflow</div>',
    unsafe_allow_html=True,
)

>>>>>>> 27f6a78 (Refine dashboard and batch verification workflow)
st.markdown(
    """
    <div class="step-strip">
        <div class="step-tab">
            <div class="step-head">
                <span class="step-num">01</span>
                <span class="step-icon" aria-hidden="true">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>
                </span>
            </div>
            <div class="step-name">Upload</div>
            <div class="step-desc">Add the project CSV and supporting PDFs.</div>
        </div>
        <div class="step-tab">
            <div class="step-head">
                <span class="step-num">02</span>
                <span class="step-icon" aria-hidden="true">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 11l3 3L22 4"/><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/></svg>
                </span>
            </div>
            <div class="step-name">Verify</div>
            <div class="step-desc">Cross-check amounts, dates, IDs, and locations.</div>
        </div>
        <div class="step-tab">
            <div class="step-head">
                <span class="step-num">03</span>
                <span class="step-icon" aria-hidden="true">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
                </span>
            </div>
            <div class="step-name">Review</div>
            <div class="step-desc">Inspect conflicts, unreadable scans, and rules.</div>
        </div>
        <div class="step-tab">
            <div class="step-head">
                <span class="step-num">04</span>
                <span class="step-icon" aria-hidden="true">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><path d="M9 15l2 2 4-4"/></svg>
                </span>
            </div>
            <div class="step-name">Decide</div>
            <div class="step-desc">Record your finding and export the PDF dossier.</div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)


# --------------------------------------------------
# DOCUMENTS CHECKED
# --------------------------------------------------

st.markdown(
    '<div class="section-kicker">Documents checked</div>',
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="doc-grid">
        <div class="doc-card">
            <div class="doc-head">
                <span class="doc-icon" aria-hidden="true">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/></svg>
                </span>
                <h4>Sanction Order</h4>
            </div>
            <p>Authorised scope, sanctioned amount, approval date, and project ID.</p>
        </div>
        <div class="doc-card">
            <div class="doc-head">
                <span class="doc-icon" aria-hidden="true">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="18" height="18" rx="2"/><path d="M3 9h18"/><path d="M9 21V9"/></svg>
                </span>
                <h4>Expenditure Statement</h4>
            </div>
            <p>Reported spend and totals matched against the sanction and project record.</p>
        </div>
        <div class="doc-card">
            <div class="doc-head">
                <span class="doc-icon" aria-hidden="true">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 2v20l2-1 2 1 2-1 2 1 2-1 2 1 2-1 2 1V2l-2 1-2-1-2 1-2-1-2 1-2-1-2 1Z"/><path d="M8 7h8"/><path d="M8 11h8"/><path d="M8 15h5"/></svg>
                </span>
                <h4>Bill</h4>
            </div>
            <p>Billed amounts, vendor details, and invoice dates checked for consistency.</p>
        </div>
        <div class="doc-card">
            <div class="doc-head">
                <span class="doc-icon" aria-hidden="true">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="m9 12 2 2 4-4"/></svg>
                </span>
                <h4>Completion Report</h4>
            </div>
            <p>Completion status, final cost, and location verified against earlier files.</p>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)


# --------------------------------------------------
# PROJECT SCOPE
# --------------------------------------------------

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


# --------------------------------------------------
# TESTING SUMMARY
# --------------------------------------------------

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