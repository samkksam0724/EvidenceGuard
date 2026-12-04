import random
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

SEED = 42
BASE_DIR = Path(__file__).resolve().parent.parent
OUT_DIR = BASE_DIR / "data" / "synthetic_eval"

WORKS = [
    "Construction of Community Hall", "Installation of Street Lights",
    "Development of Public Park", "Drinking Water Pipeline",
    "Primary School Classroom Block", "Rural Road Resurfacing",
    "Bus Shelter Construction", "Health Sub-Centre Renovation",
]
LOCATIONS = [
    "Bengaluru", "Mysuru", "Mangaluru", "Hubballi", "Belagavi",
    "Tumakuru", "Shivamogga", "Kalaburagi", "Udupi", "Hassan",
]
AGENCIES = [
    "ABC Construction", "XYZ Electricals", "Green Spaces Ltd",
    "Lakshmi Builders", "Sri Infra Works",
]

# One entry per project. Each non-clean type is injected exactly once per project.
PLAN = (
    ["clean"] * 8
    + ["bill_amount"] * 2
    + ["statement_amount"] * 2
    + ["completion_amount"]
    + ["sanction_amount"]
    + ["project_id"]
    + ["completion_date"] * 2
    + ["location"]
    + ["missing_bill"] * 2
)

# error type -> (field, document, status the app should report)
GROUND = {
    "clean": ("none", "none", "Supported"),
    "bill_amount": ("expenditure_amount", "bill.pdf", "Conflicting"),
    "statement_amount": ("expenditure_amount", "expenditure_statement.pdf", "Conflicting"),
    "completion_amount": ("expenditure_amount", "completion_report.pdf", "Conflicting"),
    "sanction_amount": ("sanctioned_amount", "sanction_order.pdf", "Conflicting"),
    "project_id": ("project_id", "bill.pdf", "Conflicting"),
    "completion_date": ("completion_date", "completion_report.pdf", "Conflicting"),
    "location": ("location", "completion_report.pdf", "Conflicting"),
    "missing_bill": ("expenditure_amount", "bill.pdf", "Insufficient Evidence"),
}

CSV_COLUMNS = [
    "project_id", "work_name", "location", "sanctioned_amount",
    "expenditure_amount", "sanction_date", "completion_date",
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


def make_project(number, rng):
    sanctioned = rng.randrange(5, 40) * 100000
    expenditure = sanctioned - rng.choice([0, 25000, 50000, 75000, 100000])
    sanction_date = date(2026, 1, 1) + timedelta(days=rng.randrange(0, 200))
    completion_date = sanction_date + timedelta(days=rng.randrange(90, 240))
    return {
        "project_id": f"SYN{number:03d}",
        "work_name": rng.choice(WORKS),
        "location": rng.choice(LOCATIONS),
        "implementing_agency": rng.choice(AGENCIES),
        "sanctioned_amount": sanctioned,
        "expenditure_amount": expenditure,
        "sanction_date": sanction_date,
        "completion_date": completion_date,
    }


def write_documents(folder, p, error, rng):
    pid = p["project_id"]
    # Values each document will show (start correct, then inject the error)
    order_amount = p["sanctioned_amount"]
    statement_total = p["expenditure_amount"]
    bill_amount = p["expenditure_amount"]
    report_amount = p["expenditure_amount"]
    bill_pid = pid
    report_date = p["completion_date"]
    report_location = p["location"]

    delta = rng.choice([5000, 10000, 25000, 50000])
    if error == "sanction_amount":
        order_amount += delta
    elif error == "statement_amount":
        statement_total += delta
    elif error == "bill_amount":
        bill_amount += delta
    elif error == "completion_amount":
        report_amount += delta
    elif error == "project_id":
        bill_pid = f"SYN{rng.randrange(900, 999)}"
    elif error == "completion_date":
        report_date = p["completion_date"] + timedelta(days=30)
    elif error == "location":
        report_location = rng.choice([x for x in LOCATIONS if x != p["location"]])

    create_pdf(folder / "sanction_order.pdf", "SANCTION ORDER", [
        "Government of India - Synthetic Sample",
        "Document Type: Sanction Order",
        f"Project ID: {pid}",
        f"Work Name: {p['work_name']}",
        f"Location: {p['location']}",
        f"Sanctioned Amount: {format_amount(order_amount)}",
        f"Sanction Date: {p['sanction_date']}",
        f"Implementing Agency: {p['implementing_agency']}",
        "Status: Approved",
    ])

    e1 = round(statement_total * 0.40)
    e2 = round(statement_total * 0.35)
    e3 = statement_total - e1 - e2
    create_pdf(folder / "expenditure_statement.pdf", "EXPENDITURE STATEMENT", [
        "Government of India - Synthetic Sample",
        "Document Type: Expenditure Statement",
        f"Project ID: {pid}",
        f"Work Name: {p['work_name']}",
        f"Sanctioned Amount: {format_amount(p['sanctioned_amount'])}",
        f"Total Expenditure: {format_amount(statement_total)}",
        "",
        "Expense Breakdown:",
        f"Material Costs: {format_amount(e1)}",
        f"Labour Costs: {format_amount(e2)}",
        f"Other Costs: {format_amount(e3)}",
        f"Statement Date: {p['completion_date']}",
    ])

    if error != "missing_bill":
        bill_date = p["sanction_date"] + timedelta(days=60)
        create_pdf(folder / "bill.pdf", "PROJECT BILL", [
            "Government of India - Synthetic Sample",
            "Document Type: Final Bill",
            f"Bill Number: BILL-{pid}-001",
            f"Project ID: {bill_pid}",
            f"Work Name: {p['work_name']}",
            f"Vendor: {p['implementing_agency']}",
            f"Bill Date: {bill_date}",
            f"Bill Amount: {format_amount(bill_amount)}",
            "Payment Status: Recorded",
        ])

    create_pdf(folder / "completion_report.pdf", "COMPLETION REPORT", [
        "Government of India - Synthetic Sample",
        "Document Type: Completion Report",
        f"Project ID: {pid}",
        f"Work Name: {p['work_name']}",
        f"Location: {report_location}",
        f"Implementing Agency: {p['implementing_agency']}",
        f"Completion Date: {report_date}",
        "Completion Status: Completed",
        f"Reported Expenditure: {format_amount(report_amount)}",
    ])


def main():
    rng = random.Random(SEED)
    plan = PLAN[:]
    rng.shuffle(plan)

    projects, truth = [], []
    for i, error in enumerate(plan, start=1):
        p = make_project(i, rng)
        write_documents(OUT_DIR / "documents" / p["project_id"], p, error, rng)
        projects.append(p)
        field, document, expected = GROUND[error]
        truth.append({
            "project_id": p["project_id"],
            "error_type": error,
            "field": field,
            "document": document,
            "expected_status": expected,
        })

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(projects, columns=CSV_COLUMNS).to_csv(
        OUT_DIR / "project_records.csv", index=False
    )
    pd.DataFrame(truth).to_csv(OUT_DIR / "ground_truth.csv", index=False)
    print(f"Generated {len(projects)} projects in {OUT_DIR}")
    print(pd.DataFrame(truth)["error_type"].value_counts().to_string())


if __name__ == "__main__":
    main()