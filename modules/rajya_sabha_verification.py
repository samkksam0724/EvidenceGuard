
import pandas as pd
from decimal import Decimal, InvalidOperation

from modules.verification import create_finding, make_source


def verify_mp_allocations(df):
    """Validate MP allocation records and reconcile them with the published total."""

    serial_col = "Sr. No."
    name_col = "Hon'ble Members of Parliaments"
    amount_col = "Allocated AMOUNT ( ₹ )"
    source_file = "rajya_sabha_allocated_limits.csv"

    required_columns = [
        serial_col,
        "State",
        name_col,
        "Constituency",
        amount_col,
    ]

    missing_columns = [col for col in required_columns if col not in df.columns]

    if missing_columns:
        raise ValueError(f"Missing required columns: {missing_columns}")

    def parse_amount(value):
        if pd.isna(value):
            return None

        try:
            cleaned = str(value).replace(",", "").replace("₹", "").strip()
            if not cleaned:
                return None
            return Decimal(cleaned).quantize(Decimal("0.01"))
        except (InvalidOperation, ValueError):
            return None

    # Separate MP records from the published Grand Total row.
    serial_numbers = pd.to_numeric(df[serial_col], errors="coerce")
    mp_df = df[serial_numbers.notna()].copy()

    total_rows = df[
        df[serial_col].astype(str).str.strip().str.casefold() == "grand total"
    ]

    if total_rows.empty:
        raise ValueError("Published Grand Total row not found.")

    amounts = mp_df[amount_col].apply(parse_amount)
    published_total = parse_amount(total_rows.iloc[-1][amount_col])

    normalized_names = (
        mp_df[name_col]
        .fillna("")
        .astype(str)
        .str.strip()
        .str.casefold()
    )

    duplicate_names = int(
        normalized_names[normalized_names != ""].duplicated().sum()
    )

    mp_serials = pd.to_numeric(mp_df[serial_col], errors="coerce")

    duplicate_serials = int(mp_serials.duplicated().sum())

    negative_amounts = int(
        sum(value is not None and value < 0 for value in amounts)
    )

    missing_amount_rows = mp_df[amounts.isna()]

    calculated_total = sum(
        (value for value in amounts if value is not None),
        Decimal("0")
    )

    total_matches = (
        published_total is not None
        and calculated_total == published_total
    )

    findings = []

    def add_finding(field, check_type, result, explanation,
                    source_value, difference=None):
        source = make_source(
            source_file=source_file,
            value=str(source_value)
        )

        findings.append(
            create_finding(
                field=field,
                sources=[source],
                check_type=check_type,
                result=result,
                explanation=explanation,
                difference=difference
            )
        )

    # 1. Missing allocation amounts.
    if len(missing_amount_rows) > 0:
        for _, row in missing_amount_rows.iterrows():
            add_finding(
                "allocated_amount",
                "missing_field",
                "unable",
                f"Allocation amount is missing for MP "
                f"{row[name_col]} (Serial No. {row[serial_col]}).",
                f"{row[name_col]}, {row['State']}, {row['Constituency']}"
            )
    else:
        add_finding(
            "allocated_amount",
            "field_completeness",
            "pass",
            "All MP records have allocation amounts.",
            f"{len(mp_df)} MP records"
        )

    # 2. Duplicate MP names.
    add_finding(
        "mp_name",
        "duplicate_check",
        "conflict" if duplicate_names else "pass",
        f"{duplicate_names} duplicate MP name entries found."
        if duplicate_names else "No duplicate MP names found.",
        f"Records checked: {len(mp_df)}"
    )

    # 3. Duplicate serial numbers.
    add_finding(
        "serial_number",
        "duplicate_check",
        "conflict" if duplicate_serials else "pass",
        f"{duplicate_serials} duplicate serial number entries found."
        if duplicate_serials else "No duplicate serial numbers found.",
        f"Records checked: {len(mp_df)}"
    )

    # 4. Negative allocation amounts.
    add_finding(
        "allocated_amount",
        "amount_validation",
        "conflict" if negative_amounts else "pass",
        f"{negative_amounts} negative allocation amounts found."
        if negative_amounts else "No negative allocation amounts found.",
        f"Records checked: {len(mp_df)}"
    )

    # 5. Reconcile calculated total with published Grand Total.
    add_finding(
        "allocated_total",
        "total_reconciliation",
        "pass" if total_matches else "conflict",
        (
            "The sum of available MP allocation amounts matches "
            "the published Grand Total. This does not resolve "
            "any individually missing amounts."
            if total_matches else
            "The calculated allocation total does not match "
            "the published Grand Total."
        ),
        f"Calculated: {calculated_total}; Published: {published_total}",
        difference=(
            str(calculated_total - published_total)
            if published_total is not None else None
        )
    )

    return {
        "project_id": "Rajya Sabha MP Allocation Dataset",
        "record_count": len(mp_df),
        "missing_amounts": int(amounts.isna().sum()),
        "duplicate_mp_names": duplicate_names,
        "duplicate_serial_numbers": duplicate_serials,
        "negative_amounts": negative_amounts,
        "calculated_total": calculated_total,
        "published_total": published_total,
        "total_matches": total_matches,
        "findings": findings
    }
