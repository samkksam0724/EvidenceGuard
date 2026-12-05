"""Generate synthetic projects under data/synthetic_dup/ to test duplicate bill detection."""

from pathlib import Path

import pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

BASE_DIR = Path(__file__).resolve().parent.parent
OUT_DIR = BASE_DIR / "data" / "synthetic_dup"

CSV_COLUMNS = [
    "project_id",
    "work_name",
    "location",
    "sanctioned_amount",
    "expenditure_amount",
    "sanction_date",
    "completion_date",
    "implementing_agency",
]


def format_amount(amount):
    return "Rs. " + format(int(amount), ",")


def create_pdf(filename, title, lines):
    filename.parent.mkdir(parents=True, exist_ok=True)
    pdf = canvas.Canvas(str(filename), pagesize=A4)
    _, height = A4
    y = height - 70
    pdf.setTitle(title)
    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(50, y, title)
    y -= 40
    pdf.setFont("Helvetica", 11)
    for line in lines:
        pdf.drawString(50, y, str(line))
        y -= 25
    pdf.save()


def main():
    projects = [
        # Pair 1 (DUP001 & DUP002): same bill number, different vendor/amount/date
        {
            "project_id": "DUP001",
            "work_name": "Rural Road Resurfacing",
            "location": "Mysuru",
            "sanctioned_amount": 1200000,
            "expenditure_amount": 1150000,
            "sanction_date": "2026-01-10",
            "completion_date": "2026-05-20",
            "implementing_agency": "ABC Construction",
            "bill": {
                "bill_number": "BILL-SHARED-999",
                "vendor": "ABC Construction",
                "bill_date": "2026-03-10",
                "bill_amount": 1150000,
            },
        },
        {
            "project_id": "DUP002",
            "work_name": "Bus Shelter Construction",
            "location": "Udupi",
            "sanctioned_amount": 950000,
            "expenditure_amount": 900000,
            "sanction_date": "2026-02-05",
            "completion_date": "2026-06-15",
            "implementing_agency": "XYZ Electricals",
            "bill": {
                "bill_number": "BILL-SHARED-999",
                "vendor": "XYZ Electricals",
                "bill_date": "2026-04-02",
                "bill_amount": 900000,
            },
        },
        # Pair 2 (DUP003 & DUP004): different bill numbers, same vendor + amount + date
        {
            "project_id": "DUP003",
            "work_name": "Drinking Water Pipeline",
            "location": "Belagavi",
            "sanctioned_amount": 800000,
            "expenditure_amount": 750000,
            "sanction_date": "2026-02-15",
            "completion_date": "2026-06-30",
            "implementing_agency": "Sri Infra Works",
            "bill": {
                "bill_number": "BILL-DUP003-001",
                "vendor": "Sri Infra Works",
                "bill_date": "2026-04-15",
                "bill_amount": 750000,
            },
        },
        {
            "project_id": "DUP004",
            "work_name": "Health Sub-Centre Renovation",
            "location": "Hassan",
            "sanctioned_amount": 850000,
            "expenditure_amount": 750000,
            "sanction_date": "2026-02-20",
            "completion_date": "2026-07-05",
            "implementing_agency": "Sri Infra Works",
            "bill": {
                "bill_number": "BILL-DUP004-001",
                "vendor": "Sri Infra Works",
                "bill_date": "15/04/2026",
                "bill_amount": 750000,
            },
        },
        # Negative control (DUP005): same amount (750000) as DUP003/DUP004,
        # but different bill number, vendor, and date -> must NOT be flagged.
        {
            "project_id": "DUP005",
            "work_name": "Development of Public Park",
            "location": "Bengaluru",
            "sanctioned_amount": 800000,
            "expenditure_amount": 750000,
            "sanction_date": "2026-03-01",
            "completion_date": "2026-08-01",
            "implementing_agency": "Lakshmi Builders",
            "bill": {
                "bill_number": "BILL-DUP005-001",
                "vendor": "Lakshmi Builders",
                "bill_date": "2026-06-20",
                "bill_amount": 750000,
            },
        },
        # Project with no bill PDF (DUP006): must be skipped cleanly.
        {
            "project_id": "DUP006",
            "work_name": "Installation of Street Lights",
            "location": "Tumakuru",
            "sanctioned_amount": 600000,
            "expenditure_amount": 550000,
            "sanction_date": "2026-03-15",
            "completion_date": "2026-07-25",
            "implementing_agency": "Green Spaces Ltd",
            "bill": None,
        },
    ]

    for p in projects:
        folder = OUT_DIR / "documents" / p["project_id"]
        create_pdf(
            folder / "sanction_order.pdf",
            "SANCTION ORDER",
            [
                "Government of India - Synthetic Sample",
                "Document Type: Sanction Order",
                f"Project ID: {p['project_id']}",
                f"Work Name: {p['work_name']}",
                f"Location: {p['location']}",
                f"Sanctioned Amount: {format_amount(p['sanctioned_amount'])}",
                f"Sanction Date: {p['sanction_date']}",
                f"Implementing Agency: {p['implementing_agency']}",
                "Status: Approved",
            ],
        )

        if p["bill"] is not None:
            b = p["bill"]
            create_pdf(
                folder / "bill.pdf",
                "PROJECT BILL",
                [
                    "Government of India - Synthetic Sample",
                    "Document Type: Final Bill",
                    f"Bill Number: {b['bill_number']}",
                    f"Project ID: {p['project_id']}",
                    f"Work Name: {p['work_name']}",
                    f"Vendor: {b['vendor']}",
                    f"Bill Date: {b['bill_date']}",
                    f"Bill Amount: {format_amount(b['bill_amount'])}",
                    "Payment Status: Recorded",
                ],
            )

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(projects, columns=CSV_COLUMNS).to_csv(
        OUT_DIR / "project_records.csv", index=False
    )
    print(f"Generated {len(projects)} synthetic duplicate-test projects in {OUT_DIR}")


if __name__ == "__main__":
    main()
