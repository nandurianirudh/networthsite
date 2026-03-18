"""
Generate blank Excel upload templates for all asset/liability categories.
Run once: python create_templates.py
"""

import os
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment

TEMPLATES_DIR = os.path.join(os.path.dirname(__file__), "app", "templates")
os.makedirs(TEMPLATES_DIR, exist_ok=True)


def make_template(filename: str, headers: list[str], sample_rows: list[list] = None):
    wb = openpyxl.Workbook()
    ws = wb.active

    header_fill = PatternFill("solid", fgColor="1A3C34")
    header_font = Font(bold=True, color="FFFFFF", size=11)

    for col, h in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=h)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center")
        ws.column_dimensions[cell.column_letter].width = max(len(h) + 4, 18)

    if sample_rows:
        for r_idx, row in enumerate(sample_rows, 2):
            for c_idx, val in enumerate(row, 1):
                ws.cell(row=r_idx, column=c_idx, value=val)

    path = os.path.join(TEMPLATES_DIR, filename)
    wb.save(path)
    print(f"Created: {path}")


if __name__ == "__main__":
    make_template("fd_template.xlsx", [
        "bank_name", "principal_inr", "interest_rate", "compounding",
        "start_date", "maturity_date", "notes"
    ], [["HDFC Bank", 100000, 7.25, "quarterly", "2024-01-01", "2025-01-01", ""]])

    make_template("loans_template.xlsx", [
        "loan_type", "lender", "outstanding_principal_inr", "interest_rate",
        "emi_inr", "remaining_tenure_months", "next_due_date", "notes"
    ], [["student", "SBI", 500000, 9.5, 8500, 60, "2026-04-05", ""]])

    make_template("credit_cards_template.xlsx", [
        "card_name", "issuer", "outstanding_inr", "credit_limit_inr", "payment_due_date"
    ], [["HDFC Regalia", "HDFC Bank", 15000, 200000, "2026-03-20"]])

    make_template("us_equities_template.xlsx", [
        "ticker", "quantity", "avg_buy_price_usd", "notes"
    ], [["AAPL", 5, 175.50, "Apple stock"]])

    make_template("coin_collection_template.xlsx", [
        "coin_name", "mint_year", "metal", "quantity", "estimated_value_per_coin_inr", "notes"
    ], [["Republic India 5 Rupee", 1972, "silver", 3, 2500, "Indian Mint"]])

    make_template("ppf_template.xlsx", [
        "current_balance_inr", "annual_interest_rate", "last_updated_date"
    ], [[250000, 7.1, "2026-03-01"]])

    make_template("epf_template.xlsx", [
        "current_balance_inr", "employee_contribution_ytd", "employer_contribution_ytd", "last_updated_date"
    ], [[180000, 25000, 25000, "2026-03-01"]])

    make_template("emergency_fund_template.xlsx", [
        "institution_name", "current_balance_inr", "notes"
    ], [["HDFC Savings", 300000, "6 months expenses"]])

    make_template("bank_balance_template.xlsx", [
        "bank_name", "account_type", "balance_inr", "as_of_date"
    ], [["HDFC Bank", "savings", 75000, "2026-03-12"]])

    print("\nAll templates created successfully!")
