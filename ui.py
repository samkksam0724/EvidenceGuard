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

.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
    max-width: 1180px;
}

[data-testid="stHeader"] {
    background: transparent;
}

h1, h2, h3, h4,
.side-title,
.case-title,
.folder-title,
.welcome-title {
    font-family: Georgia, "Times New Roman", Times, serif;
}

h1, h2, h3, h4,
.case-title,
.folder-title {
    color: #1f2421;
}

[data-testid="stHeading"] h2,
[data-testid="stHeading"] h3 {
    color: #0f3d4a;
    letter-spacing: -0.01em;
    padding-bottom: 6px;
    border-bottom: 1px solid #e6e2d8;
    margin-top: 1.1rem;
    margin-bottom: 0.75rem;
}

/* Welcome screen */
.st-key-welcome_card,
[data-testid="stVerticalBlockBorderWrapper"]:has(.welcome-marker) {
    background-color: #ffffff;
    border: 1px solid #dfd9cc;
    border-top: 4px solid #0f3d4a;
    border-radius: 10px;
    box-shadow: 0 14px 36px rgba(15, 61, 74, 0.09), 0 2px 8px rgba(0, 0, 0, 0.04);
    padding: 34px 36px 32px 36px;
    margin-top: clamp(16px, 6vh, 64px);
    text-align: center;
}
.welcome-top-accent {
    width: 64px;
    height: 3px;
    background: linear-gradient(90deg, transparent, #c8892b, transparent);
    margin: 0 auto 20px auto;
    border-radius: 999px;
}
.welcome-logo {
    display: flex;
    justify-content: center;
    align-items: center;
    margin: 0 auto 18px auto;
}
.welcome-title {
    font-size: 38px;
    font-weight: 700;
    color: #0f3d4a;
    letter-spacing: -0.015em;
    line-height: 1.15;
    margin: 0 0 8px 0;
}
.welcome-subtitle {
    font-size: 13px;
    font-weight: 700;
    letter-spacing: 0.11em;
    text-transform: uppercase;
    color: #5c4318;
    background: #f3e9d2;
    border: 1px solid #d4c39b;
    border-radius: 999px;
    display: inline-block;
    padding: 5px 14px;
    margin: 2px auto 18px auto;
}
.welcome-divider {
    width: 56px;
    height: 1px;
    background: #d4c39b;
    margin: 0 auto 16px auto;
}
.welcome-tagline {
    font-family: Georgia, "Times New Roman", Times, serif;
    font-style: italic;
    font-size: 17px;
    color: #3f4441;
    line-height: 1.55;
    margin: 0 0 22px 0;
}

/* Deep ink-teal sidebar with high-contrast light navigation */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0f3d4a 0%, #0b303a 100%);
    border-right: 1px solid #08232b;
}
[data-testid="stSidebar"] > div:first-child {
    background: transparent;
}
.side-brand {
    display: flex;
    align-items: center;
    gap: 11px;
    padding: 4px 4px 14px 4px;
    margin-bottom: 12px;
    border-bottom: 1px solid rgba(200, 137, 43, 0.35);
}
.side-logo {
    flex-shrink: 0;
    display: flex;
    align-items: center;
}
.side-brand-text {
    min-width: 0;
}
[data-testid="stSidebar"] .side-title {
    font-size: 18px;
    font-weight: 700;
    color: #faf7f0;
    line-height: 1.15;
    letter-spacing: 0.01em;
    margin: 0;
}
[data-testid="stSidebar"] .side-sub {
    font-size: 10.5px;
    font-weight: 600;
    letter-spacing: 0.05em;
    text-transform: uppercase;
    color: #bfd0cf;
    margin: 3px 0 0 0;
    line-height: 1.3;
}
.side-nav-label {
    font-size: 10.5px;
    font-weight: 700;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    color: #96b3b2;
    margin: 2px 0 6px 8px;
}
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"],
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] * {
    color: #e9f0ef;
}
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] {
    border-radius: 6px;
    border-left: 3px solid transparent;
    padding: 6px 10px;
    margin-bottom: 2px;
    transition: background-color 0.16s ease, border-color 0.16s ease;
}
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] p {
    font-size: 14px;
    font-weight: 500;
    letter-spacing: 0.01em;
}
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:hover {
    background-color: rgba(255, 255, 255, 0.09);
}
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][aria-current="page"] {
    background-color: rgba(200, 137, 43, 0.20);
    border-left: 3px solid #d49635;
}
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][aria-current="page"],
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][aria-current="page"] * {
    color: #ffffff;
    font-weight: 600;
}
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][aria-current="page"] [data-testid="stIconMaterial"] {
    color: #e8be6b;
}
[data-testid="stSidebar"] [data-testid="stCaptionContainer"],
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] * {
    color: #cbd8d6;
}
[data-testid="stSidebar"] hr {
    border-color: rgba(255, 255, 255, 0.16);
    margin: 14px 0;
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
    border-radius: 6px;
    padding: 14px 14px 16px 14px;
    margin-top: 6px;
    box-shadow: 0 2px 6px rgba(0, 0, 0, 0.14);
}
.side-box small {
    color: #57534e;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    font-size: 10.5px;
    font-weight: 600;
}
.side-box b {
    color: #0f3d4a;
    font-size: 15px;
    font-variant-numeric: lining-nums tabular-nums;
}
.side-stamp-wrap {
    padding: 8px 2px 4px 2px;
}
.side-empty {
    background: rgba(255, 255, 255, 0.05);
    border: 1px dashed rgba(203, 216, 214, 0.28);
    border-radius: 6px;
    padding: 10px 12px;
    font-size: 12.5px;
    color: #cbd8d6;
    line-height: 1.45;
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
    border: 1px solid #e2dfd7;
    border-radius: 0 8px 8px 8px;
    padding: 20px 24px;
    box-shadow: 0 2px 6px rgba(15, 61, 74, 0.05);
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
    font-size: 25px;
    font-weight: 700;
    color: #0f3d4a;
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
    border: 1px solid #e2dfd7;
    border-radius: 8px;
    padding: 18px 22px;
    margin: 6px 0 24px 0;
    box-shadow: 0 2px 6px rgba(15, 61, 74, 0.05);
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
    border: 1px solid #e2dfd7;
    border-radius: 8px;
    box-shadow: 0 2px 6px rgba(15, 61, 74, 0.05);
}
[data-testid="stLayoutWrapper"] [data-testid="stVerticalBlock"] {
    border-radius: 8px;
}

[data-testid="stMetric"] {
    background: #ffffff;
    border: 1px solid #e2dfd7;
    border-top: 3px solid #0f3d4a;
    border-radius: 8px;
    padding: 16px 20px;
    box-shadow: 0 2px 6px rgba(15, 61, 74, 0.05);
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

/* Tables and dropzones */
[data-testid="stDataFrame"] {
    font-variant-numeric: lining-nums tabular-nums;
    border: 1px solid #e2dfd7;
    border-radius: 8px;
    overflow: hidden;
    box-shadow: 0 1px 4px rgba(15, 61, 74, 0.05);
    background: #ffffff;
}
[data-testid="stFileUploaderDropzone"] {
    background-color: #faf8f4;
    border: 1.5px dashed #cfc8b8;
    border-radius: 8px;
    transition: border-color 0.16s ease, background-color 0.16s ease;
}
[data-testid="stFileUploaderDropzone"]:hover {
    border-color: #0f3d4a;
    background-color: #f3f6f6;
}

/* Buttons */
button[kind="primary"], [data-testid="stBaseButton-primary"] {
    background-color: #0f3d4a;
    border-color: #0f3d4a;
    color: #ffffff;
    border-radius: 6px;
    font-weight: 600;
    letter-spacing: 0.01em;
    padding: 0.5rem 1.15rem;
    box-shadow: 0 1px 3px rgba(15, 61, 74, 0.18);
    transition: background-color 0.16s ease, border-color 0.16s ease, box-shadow 0.16s ease, transform 0.12s ease;
}
button[kind="primary"]:hover, [data-testid="stBaseButton-primary"]:hover {
    background-color: #0a2b34;
    border-color: #0a2b34;
    color: #ffffff;
    box-shadow: 0 3px 9px rgba(15, 61, 74, 0.24);
}
button[kind="primary"]:focus-visible, [data-testid="stBaseButton-primary"]:focus-visible {
    box-shadow: 0 0 0 3px rgba(200, 137, 43, 0.35);
}
button[kind="secondary"], [data-testid="stBaseButton-secondary"],
[data-testid="stDownloadButton"] button {
    border-radius: 6px;
    border: 1px solid #cfc8b8;
    background-color: #fffdf9;
    color: #1f2421;
    font-weight: 500;
    padding: 0.45rem 1rem;
    transition: background-color 0.16s ease, border-color 0.16s ease, color 0.16s ease;
}
button[kind="secondary"]:hover, [data-testid="stBaseButton-secondary"]:hover,
[data-testid="stDownloadButton"] button:hover {
    background-color: #f7f3ea;
    border-color: #c8892b;
    color: #0f3d4a;
}

/* Home page Audit Command Centre hero, KPI cards, workflow, documents, scope, and facts */
.st-key-cover_card,
[data-testid="stVerticalBlockBorderWrapper"]:has(.cover-marker) {
    background: linear-gradient(135deg, #ffffff 0%, #fcfaf4 100%);
    border: 1px solid #dfd9cc;
    border-top: 4px solid #0f3d4a;
    border-radius: 10px;
    box-shadow: 0 4px 16px rgba(15, 61, 74, 0.06);
    padding: 14px 18px 16px 18px;
}
.cover-tab {
    display: inline-block;
    background: #f3e9d2;
    color: #5c4318;
    border: 1px solid #d4c39b;
    border-top: 2px solid #c8892b;
    border-radius: 4px;
    padding: 3px 11px;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    margin-bottom: 12px;
}
.cover-title {
    font-family: Georgia, "Times New Roman", Times, serif;
    font-size: clamp(26px, 3vw, 33px);
    font-weight: 700;
    color: #0f3d4a;
    letter-spacing: -0.015em;
    margin: 0 0 8px 0;
    line-height: 1.18;
}
.cover-purpose {
    color: #44403c;
    font-size: 15.5px;
    line-height: 1.55;
    max-width: 760px;
    margin: 0 0 14px 0;
}
.section-kicker {
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.09em;
    text-transform: uppercase;
    color: #0f3d4a;
    margin: 20px 0 10px 0;
    display: flex;
    align-items: center;
    gap: 8px;
}
.section-kicker::before {
    content: "";
    display: inline-block;
    width: 14px;
    height: 2px;
    background: #c8892b;
    border-radius: 2px;
}
.kpi-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
    gap: 12px;
    margin-bottom: 6px;
}
.kpi-card {
    background: #ffffff;
    border: 1px solid #e2dfd7;
    border-top: 3px solid #0f3d4a;
    border-radius: 8px;
    padding: 14px 16px 13px 16px;
    box-shadow: 0 2px 6px rgba(15, 61, 74, 0.05);
    transition: transform 0.15s ease, box-shadow 0.15s ease;
}
.kpi-card:hover {
    transform: translateY(-1px);
    box-shadow: 0 4px 12px rgba(15, 61, 74, 0.08);
}
.kpi-card-reviewed { border-top-color: #0f3d4a; }
.kpi-card-supported { border-top-color: #22c55e; }
.kpi-card-conflicting { border-top-color: #ef4444; }
.kpi-card-insufficient { border-top-color: #c8892b; }
.kpi-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    margin-bottom: 6px;
}
.kpi-label {
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.07em;
    text-transform: uppercase;
    color: #57534e;
}
.kpi-icon {
    width: 26px;
    height: 26px;
    border-radius: 6px;
    background: #f7f4ec;
    border: 1px solid #e6decb;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    color: #0f3d4a;
    flex-shrink: 0;
}
.kpi-card-supported .kpi-icon { color: #15803d; background: rgba(34, 197, 94, 0.10); border-color: rgba(34, 197, 94, 0.25); }
.kpi-card-conflicting .kpi-icon { color: #b91c1c; background: rgba(239, 68, 68, 0.10); border-color: rgba(239, 68, 68, 0.24); }
.kpi-card-insufficient .kpi-icon { color: #8a5d19; background: rgba(200, 137, 43, 0.14); border-color: rgba(200, 137, 43, 0.30); }
.kpi-value {
    font-family: Georgia, "Times New Roman", Times, serif;
    font-size: 28px;
    font-weight: 700;
    color: #0f3d4a;
    line-height: 1.15;
    font-variant-numeric: lining-nums tabular-nums;
    margin-bottom: 3px;
}
.kpi-sub {
    font-size: 12px;
    color: #57534e;
    line-height: 1.35;
}
.step-strip {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
    gap: 12px;
    margin-bottom: 6px;
}
.step-tab {
    background: #ffffff;
    border: 1px solid #e2dfd7;
    border-top: 2.5px solid #c8892b;
    border-radius: 8px;
    padding: 15px 16px;
    box-shadow: 0 2px 6px rgba(15, 61, 74, 0.05);
    transition: transform 0.15s ease, box-shadow 0.15s ease, border-color 0.15s ease;
}
.step-tab:hover {
    transform: translateY(-1px);
    box-shadow: 0 4px 12px rgba(15, 61, 74, 0.08);
    border-top-color: #0f3d4a;
}
.step-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    margin-bottom: 10px;
}
.step-num {
    display: inline-block;
    background: #f3e9d2;
    color: #5c4318;
    border: 1px solid #d4c39b;
    border-radius: 4px;
    padding: 2px 8px;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.06em;
    font-variant-numeric: lining-nums tabular-nums;
}
.step-icon {
    width: 30px;
    height: 30px;
    border-radius: 7px;
    background: #f3f7f7;
    border: 1px solid #d7e3e4;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    color: #0f3d4a;
    flex-shrink: 0;
}
.step-name {
    font-family: Georgia, "Times New Roman", Times, serif;
    font-size: 16.5px;
    font-weight: 700;
    color: #0f3d4a;
    margin-bottom: 4px;
}
.step-desc {
    font-size: 13px;
    color: #57534e;
    line-height: 1.45;
}
.doc-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
    gap: 12px;
    margin-bottom: 16px;
}
.doc-card {
    background: #ffffff;
    border: 1px solid #e2dfd7;
    border-top: 2.5px solid #0f3d4a;
    border-radius: 8px;
    padding: 15px 17px;
    box-shadow: 0 2px 6px rgba(15, 61, 74, 0.05);
    transition: transform 0.15s ease, box-shadow 0.15s ease;
}
.doc-card:hover {
    transform: translateY(-1px);
    box-shadow: 0 4px 12px rgba(15, 61, 74, 0.08);
}
.doc-head {
    display: flex;
    align-items: center;
    gap: 10px;
    margin-bottom: 8px;
}
.doc-icon {
    width: 30px;
    height: 30px;
    border-radius: 7px;
    background: #f8f3e6;
    border: 1px solid #dfd0ac;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    color: #8a5d19;
    flex-shrink: 0;
}
.doc-card h4 {
    font-size: 15.5px;
    font-weight: 700;
    color: #0f3d4a;
    margin: 0;
    line-height: 1.25;
}
.doc-card p {
    font-size: 13px;
    color: #57534e;
    margin: 0;
    line-height: 1.45;
}
.scope-box {
    background: #ffffff;
    border: 1px solid #e2dfd7;
    border-left: 3px solid #0f3d4a;
    border-radius: 8px;
    padding: 16px 20px;
    margin: 4px 0 14px 0;
    box-shadow: 0 2px 6px rgba(15, 61, 74, 0.05);
}
.scope-box h4 {
    font-size: 16.5px;
    color: #0f3d4a;
    margin: 0 0 8px 0;
}
.scope-box ul {
    margin: 0;
    padding-left: 18px;
    color: #3f3f46;
    font-size: 13.5px;
    line-height: 1.55;
}
.facts-strip {
    background: #ffffff;
    border: 1px solid #e2dfd7;
    border-radius: 8px;
    padding: 12px 18px;
    box-shadow: 0 2px 6px rgba(15, 61, 74, 0.05);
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
    border-radius: 4px;
    padding: 3px 9px;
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
    border: 1px solid #e2dfd7;
    border-radius: 8px;
    padding: 18px 22px;
    margin-bottom: 14px;
    box-shadow: 0 2px 6px rgba(15, 61, 74, 0.05);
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
    color: #0f3d4a;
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
    border-radius: 6px;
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
    border-radius: 6px;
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

WELCOME_CSS = """
<style>
[data-testid="stSidebar"],
[data-testid="stSidebarCollapsedControl"],
[data-testid="collapsedControl"] {
    display: none !important;
}
.stApp {
    background: radial-gradient(
        circle at 50% 18%,
        rgba(15, 61, 74, 0.06) 0%,
        rgba(200, 137, 43, 0.05) 36%,
        #f6f5f2 75%
    );
}
</style>
"""


def shield_svg(size=76, uid="main"):
    """Return a crisp inline SVG shield emblem in the dark teal, white, and gold palette."""
    width = int(size)
    height = int(round(size * 86 / 76))
    safe_uid = re.sub(r"[^A-Za-z0-9_-]", "", str(uid)) or "main"
    return (
        f'<svg width="{width}" height="{height}" viewBox="0 0 76 86" fill="none" '
        f'xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
        f"<defs>"
        f'<linearGradient id="egShieldBg-{safe_uid}" x1="12" y1="6" x2="64" y2="80" '
        f'gradientUnits="userSpaceOnUse">'
        f'<stop offset="0%" stop-color="#144e5e"/>'
        f'<stop offset="100%" stop-color="#0a2b34"/>'
        f"</linearGradient>"
        f'<linearGradient id="egGoldRim-{safe_uid}" x1="16" y1="8" x2="60" y2="76" '
        f'gradientUnits="userSpaceOnUse">'
        f'<stop offset="0%" stop-color="#e3b35c"/>'
        f'<stop offset="50%" stop-color="#c8892b"/>'
        f'<stop offset="100%" stop-color="#a8701e"/>'
        f"</linearGradient>"
        f"</defs>"
        f'<path d="M38 4L69 16.5V40.5C69 59.8 55.8 75.6 38 82C20.2 75.6 7 59.8 7 40.5V16.5L38 4Z" '
        f'fill="url(#egShieldBg-{safe_uid})" stroke="url(#egGoldRim-{safe_uid})" stroke-width="2.5"/>'
        f'<path d="M38 11L62.5 21V40.2C62.5 55.8 52 68.7 38 74.4C24 68.7 13.5 55.8 13.5 40.2V21L38 11Z" '
        f'fill="none" stroke="rgba(243, 233, 210, 0.30)" stroke-width="1"/>'
        f'<path d="M27.5 42.5L35 50L50.5 33.5" stroke="#e3b35c" stroke-width="4.4" '
        f'stroke-linecap="round" stroke-linejoin="round"/>'
        f'<path d="M27.5 42.5L35 50L50.5 33.5" stroke="#ffffff" stroke-width="2.2" '
        f'stroke-linecap="round" stroke-linejoin="round"/>'
        f"</svg>"
    )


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


def setup(show_sidebar=True):
    """Call this first on every page."""
    st.set_page_config(
        page_title="EvidenceGuard",
        page_icon="🛡️",
        layout="wide",
        initial_sidebar_state="expanded" if show_sidebar else "collapsed",
    )
    st.markdown(CSS, unsafe_allow_html=True)
    if not show_sidebar:
        st.markdown(WELCOME_CSS, unsafe_allow_html=True)
        return

    st.session_state.setdefault("show_home", True)

    with st.sidebar:
        st.markdown(
            f"""
            <div class="side-brand">
                <div class="side-logo">{shield_svg(size=34, uid="sidebar")}</div>
                <div class="side-brand-text">
                    <div class="side-title">EvidenceGuard</div>
                    <div class="side-sub">MPLADS Verification</div>
                </div>
            </div>
            <div class="side-nav-label">Workspace</div>
            """,
            unsafe_allow_html=True,
        )

        st.page_link("app.py", label="Home", icon=":material/home:")
        st.page_link("pages/0_Upload.py", label="Upload", icon=":material/upload_file:")
        st.page_link("pages/1_Results.py", label="Results", icon=":material/fact_check:")
        st.page_link("pages/2_Decision.py", label="Decision", icon=":material/task_alt:")
        st.page_link("pages/3_Log.py", label="Decision log", icon=":material/history:")
        st.page_link("pages/4_Batch.py", label="Batch", icon=":material/inventory_2:")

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
            st.markdown(
                '<div class="side-empty">No project verified yet.</div>',
                unsafe_allow_html=True,
            )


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