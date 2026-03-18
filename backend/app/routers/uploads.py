"""
Upload router: handles file uploads for all manual asset/liability templates.
Parses .xlsx/.csv server-side, validates, stores, triggers snapshot update.
"""

import io
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Response
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
import pandas as pd
from app.database import get_db
from app.dependencies import get_current_user
from app.models import (
    User, FixedDeposit, PPFBalance, EPFBalance,
    EmergencyFund, BankAccount, CoinHolding, USEquityHolding,
    Loan, CreditCard, UploadHistory, UploadCategory,
    CompoundingType, LoanType, MetalType
)
from app.schemas import UploadHistoryOut
from app.services import compute_and_save_snapshot
import os

router = APIRouter(prefix="/uploads", tags=["Uploads"])

TEMPLATES_DIR = os.path.join(os.path.dirname(__file__), "..", "templates")
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB


def _read_file(content: bytes, filename: str) -> pd.DataFrame:
    if filename.endswith(".csv"):
        return pd.read_csv(io.BytesIO(content))
    elif filename.endswith(".xlsx"):
        return pd.read_excel(io.BytesIO(content))
    else:
        raise HTTPException(400, "Only .xlsx and .csv files are accepted")


async def _log_upload(
    db: AsyncSession, user_id: int, category: UploadCategory,
    filename: str, row_count: int, status: str, error: str | None = None
):
    log = UploadHistory(
        user_id=user_id, category=category, filename=filename,
        row_count=row_count, status=status, error_details=error
    )
    db.add(log)


TEMPLATES_DICT = {
    'fd': ['bank_name', 'principal_inr', 'interest_rate', 'compounding', 'start_date', 'maturity_date', 'notes'],
    'loans': ['loan_type', 'lender', 'outstanding_principal_inr', 'interest_rate', 'emi_inr', 'remaining_tenure_months', 'next_due_date', 'notes'],
    'credit_cards': ['card_name', 'issuer', 'outstanding_inr', 'credit_limit_inr', 'payment_due_date'],
    'us_equities': ['ticker', 'company_name', 'quantity', 'avg_buy_price_usd', 'account_type', 'notes'],
    'coin_collection': ['coin_name', 'metal', 'mint_year', 'quantity', 'estimated_value_per_coin_inr', 'notes'],
    'ppf': ['current_balance_inr', 'source_institution', 'annual_interest_rate', 'last_updated_date'],
    'epf': ['current_balance_inr', 'employee_contribution_ytd', 'employer_contribution_ytd', 'last_updated_date'],
    'emergency_fund': ['institution_name', 'current_balance_inr', 'notes'],
    'bank_balance': ['bank_name', 'account_type', 'balance_inr', 'as_of_date'],
}

@router.get("/bulk/template")
async def download_bulk_template(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    output = io.BytesIO()
    
    # Query all data
    fds = (await db.execute(select(FixedDeposit).where(FixedDeposit.user_id == current_user.id))).scalars().all()
    loans = (await db.execute(select(Loan).where(Loan.user_id == current_user.id))).scalars().all()
    cards = (await db.execute(select(CreditCard).where(CreditCard.user_id == current_user.id))).scalars().all()
    equities = (await db.execute(select(USEquityHolding).where(USEquityHolding.user_id == current_user.id))).scalars().all()
    coins = (await db.execute(select(CoinHolding).where(CoinHolding.user_id == current_user.id))).scalars().all()
    ppf = (await db.execute(select(PPFBalance).where(PPFBalance.user_id == current_user.id))).scalar_one_or_none()
    epf = (await db.execute(select(EPFBalance).where(EPFBalance.user_id == current_user.id))).scalar_one_or_none()
    efs = (await db.execute(select(EmergencyFund).where(EmergencyFund.user_id == current_user.id))).scalars().all()
    banks = (await db.execute(select(BankAccount).where(BankAccount.user_id == current_user.id))).scalars().all()

    with pd.ExcelWriter(output, engine='xlsxwriter', date_format='DD/MM/YYYY') as writer:
        pd.DataFrame([{
            "bank_name": fd.bank_name, "principal_inr": float(fd.principal_inr), "interest_rate": float(fd.interest_rate),
            "compounding": fd.compounding.value if getattr(fd, 'compounding', None) else "", 
            "start_date": fd.start_date.strftime("%d/%m/%Y") if getattr(fd, 'start_date', None) else "", 
            "maturity_date": fd.maturity_date.strftime("%d/%m/%Y") if getattr(fd, 'maturity_date', None) else "", 
            "notes": fd.notes or ""
        } for fd in fds], columns=TEMPLATES_DICT['fd']).to_excel(writer, sheet_name='fd', index=False)
        
        pd.DataFrame([{
            "loan_type": l.loan_type.value if getattr(l, 'loan_type', None) else "", 
            "lender": l.lender, "outstanding_principal_inr": float(l.outstanding_principal_inr),
            "interest_rate": float(l.interest_rate), "emi_inr": float(l.emi_inr), "remaining_tenure_months": l.remaining_tenure_months,
            "next_due_date": l.next_due_date.strftime("%d/%m/%Y") if getattr(l, 'next_due_date', None) else "", "notes": l.notes or ""
        } for l in loans], columns=TEMPLATES_DICT['loans']).to_excel(writer, sheet_name='loans', index=False)

        pd.DataFrame([{
            "card_name": c.card_name, "issuer": c.issuer, "outstanding_inr": float(c.outstanding_inr), 
            "credit_limit_inr": float(c.credit_limit_inr), 
            "payment_due_date": c.payment_due_date.strftime("%d/%m/%Y") if getattr(c, 'payment_due_date', None) else ""
        } for c in cards], columns=TEMPLATES_DICT['credit_cards']).to_excel(writer, sheet_name='credit_cards', index=False)

        pd.DataFrame([{
            "ticker": e.ticker, "company_name": e.company_name or "", "quantity": float(e.quantity), 
            "avg_buy_price_usd": float(e.avg_buy_price_usd) if getattr(e, 'avg_buy_price_usd', None) else "",
            "account_type": e.account_type or "", "notes": e.notes or ""
        } for e in equities], columns=TEMPLATES_DICT['us_equities']).to_excel(writer, sheet_name='us_equities', index=False)

        pd.DataFrame([{
            "coin_name": c.coin_name, "metal": c.metal.value if getattr(c, 'metal', None) else "", 
            "mint_year": c.mint_year or "", "quantity": c.quantity,
            "estimated_value_per_coin_inr": float(c.estimated_value_per_coin_inr), "notes": c.notes or ""
        } for c in coins], columns=TEMPLATES_DICT['coin_collection']).to_excel(writer, sheet_name='coin_collection', index=False)

        pd.DataFrame([{"current_balance_inr": float(ppf.balance_inr), "source_institution": ppf.source_institution or "", 
                       "annual_interest_rate": float(ppf.annual_rate), 
                       "last_updated_date": ppf.last_updated.strftime("%d/%m/%Y") if getattr(ppf, 'last_updated', None) else ""}] if ppf else [], columns=TEMPLATES_DICT['ppf']).to_excel(writer, sheet_name='ppf', index=False)

        pd.DataFrame([{"current_balance_inr": float(epf.balance_inr), "employee_contribution_ytd": float(epf.employee_contribution_ytd), 
                       "employer_contribution_ytd": float(epf.employer_contribution_ytd), 
                       "last_updated_date": epf.last_updated.strftime("%d/%m/%Y") if getattr(epf, 'last_updated', None) else ""}] if epf else [], columns=TEMPLATES_DICT['epf']).to_excel(writer, sheet_name='epf', index=False)

        pd.DataFrame([{"institution_name": e.institution_name, "current_balance_inr": float(e.balance_inr), "notes": e.notes or ""} for e in efs], columns=TEMPLATES_DICT['emergency_fund']).to_excel(writer, sheet_name='emergency_fund', index=False)

        pd.DataFrame([{"bank_name": b.bank_name, "account_type": b.account_type, "balance_inr": float(b.balance_inr), 
                       "as_of_date": b.as_of_date.strftime("%d/%m/%Y") if getattr(b, 'as_of_date', None) else ""} for b in banks], columns=TEMPLATES_DICT['bank_balance']).to_excel(writer, sheet_name='bank_balance', index=False)

    output.seek(0)
    return Response(
        content=output.getvalue(), 
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", 
        headers={"Content-Disposition": "attachment; filename=networth_bulk_data.xlsx"}
    )

@router.post("/bulk/upload")
async def upload_bulk(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(400, "File exceeds 5MB limit")
    if not file.filename.endswith(".xlsx"):
        raise HTTPException(400, "Only .xlsx files are accepted for bulk upload")
        
    try:
        sheets = pd.read_excel(io.BytesIO(content), sheet_name=None)
    except Exception as e:
        raise HTTPException(400, f"Could not parse Excel file: {e}")
        
    summary = []
    errors = []
    
    for sheet_name, df_raw in sheets.items():
        if df_raw.empty: continue
        df = df_raw.copy()
        df.columns = [str(c).lower().strip() for c in df.columns]
        
        try:
            if sheet_name == "fd":
                new_items = []
                for _, row in df.iterrows():
                    new_items.append(FixedDeposit(
                        user_id=current_user.id,
                        bank_name=str(row["bank_name"]).strip(),
                        principal_inr=Decimal(str(row["principal_inr"])),
                        interest_rate=Decimal(str(row["interest_rate"])),
                        compounding=CompoundingType(str(row.get("compounding", "quarterly")).strip().lower()),
                        start_date=pd.to_datetime(row["start_date"], dayfirst=True).date(),
                        maturity_date=pd.to_datetime(row["maturity_date"], dayfirst=True).date(),
                        notes=str(row.get("notes", "")).strip() or None,
                    ))
                await db.execute(delete(FixedDeposit).where(FixedDeposit.user_id == current_user.id))
                db.add_all(new_items)
                summary.append(f"FDs: {len(new_items)}")
            elif sheet_name == "loans":
                new_items = []
                for _, row in df.iterrows():
                    new_items.append(Loan(
                        user_id=current_user.id,
                        loan_type=LoanType(str(row["loan_type"]).strip().lower()),
                        lender=str(row["lender"]).strip(),
                        outstanding_principal_inr=Decimal(str(row["outstanding_principal_inr"])),
                        interest_rate=Decimal(str(row["interest_rate"])),
                        emi_inr=Decimal(str(row["emi_inr"])),
                        remaining_tenure_months=int(row["remaining_tenure_months"]),
                        next_due_date=pd.to_datetime(row["next_due_date"], dayfirst=True).date() if pd.notna(row.get("next_due_date")) else None,
                        notes=str(row.get("notes", "")).strip() or None,
                    ))
                await db.execute(delete(Loan).where(Loan.user_id == current_user.id))
                db.add_all(new_items)
                summary.append(f"Loans: {len(new_items)}")
            elif sheet_name == "credit_cards":
                new_items = []
                for _, row in df.iterrows():
                    new_items.append(CreditCard(
                        user_id=current_user.id,
                        card_name=str(row["card_name"]).strip(),
                        issuer=str(row["issuer"]).strip(),
                        outstanding_inr=Decimal(str(row.get("outstanding_inr", "0"))),
                        credit_limit_inr=Decimal(str(row["credit_limit_inr"])),
                        payment_due_date=pd.to_datetime(row["payment_due_date"], dayfirst=True).date() if pd.notna(row.get("payment_due_date")) else None,
                    ))
                await db.execute(delete(CreditCard).where(CreditCard.user_id == current_user.id))
                db.add_all(new_items)
                summary.append(f"Credit Cards: {len(new_items)}")
            elif sheet_name == "us_equities":
                new_items = []
                for _, row in df.iterrows():
                    new_items.append(USEquityHolding(
                        user_id=current_user.id,
                        ticker=str(row["ticker"]).strip().upper(),
                        company_name=str(row["company_name"]).strip() if pd.notna(row.get("company_name")) else None,
                        quantity=Decimal(str(row["quantity"])),
                        avg_buy_price_usd=Decimal(str(row["avg_buy_price_usd"])) if pd.notna(row.get("avg_buy_price_usd")) else None,
                        account_type=str(row.get("account_type")).strip() if pd.notna(row.get("account_type")) else None,
                        notes=str(row.get("notes", "")).strip() or None,
                    ))
                await db.execute(delete(USEquityHolding).where(USEquityHolding.user_id == current_user.id))
                db.add_all(new_items)
                summary.append(f"US Equities: {len(new_items)}")
            elif sheet_name == "coin_collection":
                new_items = []
                for _, row in df.iterrows():
                    new_items.append(CoinHolding(
                        user_id=current_user.id,
                        coin_name=str(row["coin_name"]).strip(),
                        mint_year=int(row["mint_year"]) if pd.notna(row.get("mint_year")) else None,
                        metal=MetalType(str(row.get("metal", "silver")).strip().lower()),
                        quantity=int(row["quantity"]),
                        estimated_value_per_coin_inr=Decimal(str(row["estimated_value_per_coin_inr"])),
                        notes=str(row.get("notes", "")).strip() or None,
                    ))
                await db.execute(delete(CoinHolding).where(CoinHolding.user_id == current_user.id))
                db.add_all(new_items)
                summary.append(f"Coins: {len(new_items)}")
            elif sheet_name == "ppf":
                row = df.iloc[0]
                ppf = (await db.execute(select(PPFBalance).where(PPFBalance.user_id == current_user.id))).scalar_one_or_none()
                if ppf:
                    ppf.balance_inr = Decimal(str(row["current_balance_inr"]))
                    ppf.source_institution = str(row["source_institution"]).strip() if pd.notna(row.get("source_institution")) else None
                    ppf.annual_rate = Decimal(str(row.get("annual_interest_rate", "7.1")))
                    ppf.last_updated = pd.to_datetime(row["last_updated_date"], dayfirst=True).date()
                else:
                    db.add(PPFBalance(
                        user_id=current_user.id,
                        balance_inr=Decimal(str(row["current_balance_inr"])),
                        source_institution=str(row["source_institution"]).strip() if pd.notna(row.get("source_institution")) else None,
                        annual_rate=Decimal(str(row.get("annual_interest_rate", "7.1"))),
                        last_updated=pd.to_datetime(row["last_updated_date"], dayfirst=True).date(),
                    ))
                summary.append("PPF Updated")
            elif sheet_name == "epf":
                row = df.iloc[0]
                epf = (await db.execute(select(EPFBalance).where(EPFBalance.user_id == current_user.id))).scalar_one_or_none()
                if epf:
                    epf.balance_inr = Decimal(str(row["current_balance_inr"]))
                    epf.employee_contribution_ytd = Decimal(str(row.get("employee_contribution_ytd", "0")))
                    epf.employer_contribution_ytd = Decimal(str(row.get("employer_contribution_ytd", "0")))
                    epf.last_updated = pd.to_datetime(row["last_updated_date"], dayfirst=True).date()
                else:
                    db.add(EPFBalance(
                        user_id=current_user.id,
                        balance_inr=Decimal(str(row["current_balance_inr"])),
                        employee_contribution_ytd=Decimal(str(row.get("employee_contribution_ytd", "0"))),
                        employer_contribution_ytd=Decimal(str(row.get("employer_contribution_ytd", "0"))),
                        last_updated=pd.to_datetime(row["last_updated_date"], dayfirst=True).date(),
                    ))
                summary.append("EPF Updated")
            elif sheet_name == "emergency_fund":
                new_items = []
                for _, row in df.iterrows():
                    new_items.append(EmergencyFund(
                        user_id=current_user.id,
                        institution_name=str(row["institution_name"]).strip(),
                        balance_inr=Decimal(str(row["current_balance_inr"])),
                        notes=str(row.get("notes", "")).strip() or None,
                    ))
                await db.execute(delete(EmergencyFund).where(EmergencyFund.user_id == current_user.id))
                db.add_all(new_items)
                summary.append(f"Emergency Funds: {len(new_items)}")
            elif sheet_name == "bank_balance":
                new_items = []
                for _, row in df.iterrows():
                    new_items.append(BankAccount(
                        user_id=current_user.id,
                        bank_name=str(row["bank_name"]).strip(),
                        account_type=str(row["account_type"]).strip(),
                        balance_inr=Decimal(str(row["balance_inr"])),
                        as_of_date=pd.to_datetime(row["as_of_date"], dayfirst=True).date(),
                    ))
                await db.execute(delete(BankAccount).where(BankAccount.user_id == current_user.id))
                db.add_all(new_items)
                summary.append(f"Bank Accounts: {len(new_items)}")
        except Exception as e:
            errors.append(f"Error in sheet '{sheet_name}': {str(e)}")
            
    if errors:
        raise HTTPException(422, {"detail": "Validation errors across sheets", "errors": errors})
        
    await db.flush()
    await compute_and_save_snapshot(current_user.id, db)
    return {"message": f"Successfully imported: {', '.join(summary)}"}


@router.get("/history", response_model=list[UploadHistoryOut])
async def upload_history(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    rows = (await db.execute(
        select(UploadHistory).where(UploadHistory.user_id == current_user.id)
        .order_by(UploadHistory.uploaded_at.desc()).limit(100)
    )).scalars().all()
    return rows


@router.get("/{category}/template")
async def download_template(category: UploadCategory):
    path = os.path.join(TEMPLATES_DIR, f"{category.value}_template.xlsx")
    if not os.path.exists(path):
        raise HTTPException(404, f"Template for '{category.value}' not found")
    return FileResponse(path, filename=f"{category.value}_template.xlsx",
                        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


# ─── FD Upload ────────────────────────────────────────────────────────────────

@router.post("/fd")
async def upload_fds(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(400, "File exceeds 5MB limit")

    try:
        df = _read_file(content, file.filename or "upload.xlsx")
    except Exception as e:
        raise HTTPException(400, f"Could not parse file: {e}")

    required = {"bank_name", "principal_inr", "interest_rate", "compounding", "start_date", "maturity_date"}
    missing = required - set(c.lower() for c in df.columns)
    if missing:
        raise HTTPException(400, f"Missing columns: {missing}")

    df.columns = [c.lower().strip() for c in df.columns]
    errors = []
    new_fds = []

    for i, row in df.iterrows():
        row_num = int(i) + 2  # 1-indexed with header
        try:
            compounding_val = str(row.get("compounding", "quarterly")).strip().lower()
            fd = FixedDeposit(
                user_id=current_user.id,
                bank_name=str(row["bank_name"]).strip(),
                principal_inr=Decimal(str(row["principal_inr"])),
                interest_rate=Decimal(str(row["interest_rate"])),
                compounding=CompoundingType(compounding_val),
                start_date=pd.to_datetime(row["start_date"], dayfirst=True).date(),
                maturity_date=pd.to_datetime(row["maturity_date"], dayfirst=True).date(),
                notes=str(row.get("notes", "")).strip() or None,
            )
            new_fds.append(fd)
        except Exception as e:
            errors.append(f"Row {row_num}: {e}")

    if errors:
        await _log_upload(db, current_user.id, UploadCategory.fd, file.filename or "", 0, "error", "; ".join(errors))
        raise HTTPException(422, {"detail": "Validation errors", "errors": errors})

    # Replace all FDs for this user (snapshot approach per PRD §14.2)
    await db.execute(delete(FixedDeposit).where(FixedDeposit.user_id == current_user.id))
    db.add_all(new_fds)
    await db.flush()
    await compute_and_save_snapshot(current_user.id, db)
    await _log_upload(db, current_user.id, UploadCategory.fd, file.filename or "", len(new_fds), "success")
    return {"message": f"Uploaded {len(new_fds)} FDs", "rows": len(new_fds)}


# ─── Loans Upload ─────────────────────────────────────────────────────────────

@router.post("/loans")
async def upload_loans(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(400, "File exceeds 5MB limit")

    try:
        df = _read_file(content, file.filename or "upload.xlsx")
    except Exception as e:
        raise HTTPException(400, f"Could not parse file: {e}")

    df.columns = [c.lower().strip() for c in df.columns]
    errors = []
    new_loans = []

    for i, row in df.iterrows():
        row_num = int(i) + 2
        try:
            loan = Loan(
                user_id=current_user.id,
                loan_type=LoanType(str(row["loan_type"]).strip().lower()),
                lender=str(row["lender"]).strip(),
                outstanding_principal_inr=Decimal(str(row["outstanding_principal_inr"])),
                interest_rate=Decimal(str(row["interest_rate"])),
                emi_inr=Decimal(str(row["emi_inr"])),
                remaining_tenure_months=int(row["remaining_tenure_months"]),
                next_due_date=pd.to_datetime(row["next_due_date"], dayfirst=True).date() if pd.notna(row.get("next_due_date")) else None,
                notes=str(row.get("notes", "")).strip() or None,
            )
            new_loans.append(loan)
        except Exception as e:
            errors.append(f"Row {row_num}: {e}")

    if errors:
        await _log_upload(db, current_user.id, UploadCategory.loans, file.filename or "", 0, "error", "; ".join(errors))
        raise HTTPException(422, {"detail": "Validation errors", "errors": errors})

    await db.execute(delete(Loan).where(Loan.user_id == current_user.id))
    db.add_all(new_loans)
    await db.flush()
    await compute_and_save_snapshot(current_user.id, db)
    await _log_upload(db, current_user.id, UploadCategory.loans, file.filename or "", len(new_loans), "success")
    return {"message": f"Uploaded {len(new_loans)} loans", "rows": len(new_loans)}


# ─── Credit Cards Upload ──────────────────────────────────────────────────────

@router.post("/credit-cards")
async def upload_credit_cards(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(400, "File exceeds 5MB limit")
    try:
        df = _read_file(content, file.filename or "upload.xlsx")
    except Exception as e:
        raise HTTPException(400, str(e))
    df.columns = [c.lower().strip() for c in df.columns]
    errors, new_cards = [], []
    for i, row in df.iterrows():
        row_num = int(i) + 2
        try:
            c = CreditCard(
                user_id=current_user.id,
                card_name=str(row["card_name"]).strip(),
                issuer=str(row["issuer"]).strip(),
                outstanding_inr=Decimal(str(row.get("outstanding_inr", "0"))),
                credit_limit_inr=Decimal(str(row["credit_limit_inr"])),
                payment_due_date=pd.to_datetime(row["payment_due_date"], dayfirst=True).date() if pd.notna(row.get("payment_due_date")) else None,
            )
            new_cards.append(c)
        except Exception as e:
            errors.append(f"Row {row_num}: {e}")
    if errors:
        raise HTTPException(422, {"detail": "Validation errors", "errors": errors})
    await db.execute(delete(CreditCard).where(CreditCard.user_id == current_user.id))
    db.add_all(new_cards)
    await db.flush()
    await compute_and_save_snapshot(current_user.id, db)
    return {"message": f"Uploaded {len(new_cards)} credit cards"}


# ─── Coin Collection Upload ───────────────────────────────────────────────────

@router.post("/coin-collection")
async def upload_coins(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(400, "File exceeds 5MB limit")
    try:
        df = _read_file(content, file.filename or "upload.xlsx")
    except Exception as e:
        raise HTTPException(400, str(e))
    df.columns = [c.lower().strip() for c in df.columns]
    errors, new_coins = [], []
    for i, row in df.iterrows():
        row_num = int(i) + 2
        try:
            c = CoinHolding(
                user_id=current_user.id,
                coin_name=str(row["coin_name"]).strip(),
                mint_year=int(row["mint_year"]) if pd.notna(row.get("mint_year")) else None,
                metal=MetalType(str(row.get("metal", "silver")).strip().lower()),
                quantity=int(row["quantity"]),
                estimated_value_per_coin_inr=Decimal(str(row["estimated_value_per_coin_inr"])),
                notes=str(row.get("notes", "")).strip() or None,
            )
            new_coins.append(c)
        except Exception as e:
            errors.append(f"Row {row_num}: {e}")
    if errors:
        raise HTTPException(422, {"detail": "Validation errors", "errors": errors})
    await db.execute(delete(CoinHolding).where(CoinHolding.user_id == current_user.id))
    db.add_all(new_coins)
    await db.flush()
    await compute_and_save_snapshot(current_user.id, db)
    return {"message": f"Uploaded {len(new_coins)} coins"}


# ─── US Equities Upload ───────────────────────────────────────────────────────

@router.post("/us-equities")
async def upload_us_equities(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(400, "File exceeds 5MB limit")
    try:
        df = _read_file(content, file.filename or "upload.xlsx")
    except Exception as e:
        raise HTTPException(400, str(e))
    df.columns = [c.lower().strip() for c in df.columns]
    errors, new_holdings = [], []
    for i, row in df.iterrows():
        row_num = int(i) + 2
        try:
            h = USEquityHolding(
                user_id=current_user.id,
                ticker=str(row["ticker"]).strip().upper(),
                quantity=Decimal(str(row["quantity"])),
                avg_buy_price_usd=Decimal(str(row["avg_buy_price_usd"])) if pd.notna(row.get("avg_buy_price_usd")) else None,
                notes=str(row.get("notes", "")).strip() or None,
            )
            new_holdings.append(h)
        except Exception as e:
            errors.append(f"Row {row_num}: {e}")
    if errors:
        raise HTTPException(422, {"detail": "Validation errors", "errors": errors})
    await db.execute(delete(USEquityHolding).where(USEquityHolding.user_id == current_user.id))
    db.add_all(new_holdings)
    await db.flush()
    await compute_and_save_snapshot(current_user.id, db)
    return {"message": f"Uploaded {len(new_holdings)} US equity holdings"}


# ─── PPF Upload ───────────────────────────────────────────────────────────────

@router.post("/ppf")
async def upload_ppf(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    content = await file.read()
    try:
        df = _read_file(content, file.filename or "upload.xlsx")
    except Exception as e:
        raise HTTPException(400, str(e))
    df.columns = [c.lower().strip() for c in df.columns]
    row = df.iloc[0]
    ppf = (await db.execute(select(PPFBalance).where(PPFBalance.user_id == current_user.id))).scalar_one_or_none()
    if ppf:
        ppf.balance_inr = Decimal(str(row["current_balance_inr"]))
        ppf.source_institution = str(row["source_institution"]).strip() if pd.notna(row.get("source_institution")) else None
        ppf.annual_rate = Decimal(str(row.get("annual_interest_rate", "7.1")))
        ppf.last_updated = pd.to_datetime(row["last_updated_date"], dayfirst=True).date()
    else:
        ppf = PPFBalance(
            user_id=current_user.id,
            balance_inr=Decimal(str(row["current_balance_inr"])),
            source_institution=str(row["source_institution"]).strip() if pd.notna(row.get("source_institution")) else None,
            annual_rate=Decimal(str(row.get("annual_interest_rate", "7.1"))),
            last_updated=pd.to_datetime(row["last_updated_date"], dayfirst=True).date(),
        )
        db.add(ppf)
    await db.flush()
    await compute_and_save_snapshot(current_user.id, db)
    return {"message": "PPF updated"}


# ─── EPF Upload ───────────────────────────────────────────────────────────────

@router.post("/epf")
async def upload_epf(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    content = await file.read()
    try:
        df = _read_file(content, file.filename or "upload.xlsx")
    except Exception as e:
        raise HTTPException(400, str(e))
    df.columns = [c.lower().strip() for c in df.columns]
    row = df.iloc[0]
    epf = (await db.execute(select(EPFBalance).where(EPFBalance.user_id == current_user.id))).scalar_one_or_none()
    if epf:
        epf.balance_inr = Decimal(str(row["current_balance_inr"]))
        epf.employee_contribution_ytd = Decimal(str(row.get("employee_contribution_ytd", "0")))
        epf.employer_contribution_ytd = Decimal(str(row.get("employer_contribution_ytd", "0")))
        epf.last_updated = pd.to_datetime(row["last_updated_date"], dayfirst=True).date()
    else:
        epf = EPFBalance(
            user_id=current_user.id,
            balance_inr=Decimal(str(row["current_balance_inr"])),
            employee_contribution_ytd=Decimal(str(row.get("employee_contribution_ytd", "0"))),
            employer_contribution_ytd=Decimal(str(row.get("employer_contribution_ytd", "0"))),
            last_updated=pd.to_datetime(row["last_updated_date"], dayfirst=True).date(),
        )
        db.add(epf)
    await db.flush()
    await compute_and_save_snapshot(current_user.id, db)
    return {"message": "EPF updated"}


# ─── Emergency Fund Upload ────────────────────────────────────────────────────

@router.post("/emergency-fund")
async def upload_emergency_fund(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    content = await file.read()
    try:
        df = _read_file(content, file.filename or "upload.xlsx")
    except Exception as e:
        raise HTTPException(400, str(e))
    df.columns = [c.lower().strip() for c in df.columns]
    errors, new_efs = [], []
    for i, row in df.iterrows():
        try:
            ef = EmergencyFund(
                user_id=current_user.id,
                institution_name=str(row["institution_name"]).strip(),
                balance_inr=Decimal(str(row["current_balance_inr"])),
                notes=str(row.get("notes", "")).strip() or None,
            )
            new_efs.append(ef)
        except Exception as e:
            errors.append(f"Row {int(i)+2}: {e}")
    if errors:
        raise HTTPException(422, {"detail": "Validation errors", "errors": errors})
    await db.execute(delete(EmergencyFund).where(EmergencyFund.user_id == current_user.id))
    db.add_all(new_efs)
    await db.flush()
    await compute_and_save_snapshot(current_user.id, db)
    return {"message": f"Updated {len(new_efs)} emergency fund entries"}


# ─── Bank Balance Upload ──────────────────────────────────────────────────────

@router.post("/bank-balance")
async def upload_bank(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    content = await file.read()
    try:
        df = _read_file(content, file.filename or "upload.xlsx")
    except Exception as e:
        raise HTTPException(400, str(e))
    df.columns = [c.lower().strip() for c in df.columns]
    errors, new_banks = [], []
    for i, row in df.iterrows():
        try:
            b = BankAccount(
                user_id=current_user.id,
                bank_name=str(row["bank_name"]).strip(),
                account_type=str(row["account_type"]).strip(),
                balance_inr=Decimal(str(row["balance_inr"])),
                as_of_date=pd.to_datetime(row["as_of_date"], dayfirst=True).date(),
            )
            new_banks.append(b)
        except Exception as e:
            errors.append(f"Row {int(i)+2}: {e}")
    if errors:
        raise HTTPException(422, {"detail": "Validation errors", "errors": errors})
    await db.execute(delete(BankAccount).where(BankAccount.user_id == current_user.id))
    db.add_all(new_banks)
    await db.flush()
    await compute_and_save_snapshot(current_user.id, db)
    return {"message": f"Updated {len(new_banks)} bank accounts"}
