import asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy import select
from app.config import get_settings
from app.models import User, FixedDeposit, Loan, CreditCard, USEquityHolding, CoinHolding, PPFBalance, EPFBalance, EmergencyFund, BankAccount
import pandas as pd
import io

TEMPLATES_DICT = {
    'fd': ['bank_name', 'principal_inr', 'interest_rate', 'compounding', 'start_date', 'maturity_date', 'notes'],
    'loans': ['loan_type', 'lender', 'outstanding_principal_inr', 'interest_rate', 'emi_inr', 'remaining_tenure_months', 'next_due_date', 'notes'],
    'credit_cards': ['card_name', 'issuer', 'outstanding_inr', 'credit_limit_inr', 'payment_due_date'],
    'us_equities': ['ticker', 'quantity', 'avg_buy_price_usd', 'notes'],
    'coin_collection': ['coin_name', 'metal', 'mint_year', 'quantity', 'estimated_value_per_coin_inr', 'notes'],
    'ppf': ['current_balance_inr', 'source_institution', 'annual_interest_rate', 'last_updated_date'],
    'epf': ['current_balance_inr', 'employee_contribution_ytd', 'employer_contribution_ytd', 'last_updated_date'],
    'emergency_fund': ['institution_name', 'current_balance_inr', 'notes'],
    'bank_balance': ['bank_name', 'account_type', 'balance_inr', 'as_of_date'],
}

async def test_download():
    engine = create_async_engine(get_settings().database_url)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    
    async with async_session() as db:
        user = (await db.execute(select(User))).scalars().first()
        if not user:
            print("No users found.")
            return
            
        current_user_id = user.id
        print(f"Testing for user {current_user_id}")
        
        fds = (await db.execute(select(FixedDeposit).where(FixedDeposit.user_id == current_user_id))).scalars().all()
        loans = (await db.execute(select(Loan).where(Loan.user_id == current_user_id))).scalars().all()
        cards = (await db.execute(select(CreditCard).where(CreditCard.user_id == current_user_id))).scalars().all()
        equities = (await db.execute(select(USEquityHolding).where(USEquityHolding.user_id == current_user_id))).scalars().all()
        coins = (await db.execute(select(CoinHolding).where(CoinHolding.user_id == current_user_id))).scalars().all()
        ppf = (await db.execute(select(PPFBalance).where(PPFBalance.user_id == current_user_id))).scalar_one_or_none()
        epf = (await db.execute(select(EPFBalance).where(EPFBalance.user_id == current_user_id))).scalar_one_or_none()
        efs = (await db.execute(select(EmergencyFund).where(EmergencyFund.user_id == current_user_id))).scalars().all()
        banks = (await db.execute(select(BankAccount).where(BankAccount.user_id == current_user_id))).scalars().all()

        output = io.BytesIO()
        try:
            with pd.ExcelWriter(output, engine='xlsxwriter', date_format='DD/MM/YYYY') as writer:
                pd.DataFrame([{
                    "bank_name": fd.bank_name, "principal_inr": float(fd.principal_inr), "interest_rate": float(fd.interest_rate),
                    "compounding": fd.compounding.value if getattr(fd, 'compounding', None) else "", 
                    "start_date": fd.start_date.strftime("%d/%m/%Y") if getattr(fd, 'start_date', None) else "", 
                    "maturity_date": fd.maturity_date.strftime("%d/%m/%Y") if getattr(fd, 'maturity_date', None) else "", 
                    "notes": fd.notes or ""
                } for fd in fds], columns=TEMPLATES_DICT['fd']).to_excel(writer, sheet_name='fd', index=False)
                print("FDs OK")
                
                pd.DataFrame([{
                    "loan_type": getattr(l.loan_type, 'value', str(l.loan_type)) if getattr(l, 'loan_type', None) else "", 
                    "lender": l.lender, "outstanding_principal_inr": float(l.outstanding_principal_inr),
                    "interest_rate": float(l.interest_rate), "emi_inr": float(l.emi_inr), "remaining_tenure_months": l.remaining_tenure_months,
                    "next_due_date": l.next_due_date.strftime("%d/%m/%Y") if getattr(l, 'next_due_date', None) else "", "notes": l.notes or ""
                } for l in loans], columns=TEMPLATES_DICT['loans']).to_excel(writer, sheet_name='loans', index=False)
                print("Loans OK")

                pd.DataFrame([{
                    "card_name": c.card_name, "issuer": c.issuer, "outstanding_inr": float(c.outstanding_inr), 
                    "credit_limit_inr": float(c.credit_limit_inr), 
                    "payment_due_date": c.payment_due_date.strftime("%d/%m/%Y") if getattr(c, 'payment_due_date', None) else ""
                } for c in cards], columns=TEMPLATES_DICT['credit_cards']).to_excel(writer, sheet_name='credit_cards', index=False)
                print("Cards OK")

                pd.DataFrame([{
                    "ticker": e.ticker, "quantity": float(e.quantity), "avg_buy_price_usd": float(e.avg_buy_price_usd) if getattr(e, 'avg_buy_price_usd', None) else "",
                    "notes": e.notes or ""
                } for e in equities], columns=TEMPLATES_DICT['us_equities']).to_excel(writer, sheet_name='us_equities', index=False)
                print("Equities OK")

                pd.DataFrame([{
                    "coin_name": c.coin_name, "metal": getattr(c.metal, 'value', str(c.metal)) if getattr(c, 'metal', None) else "", 
                    "mint_year": c.mint_year or "", "quantity": c.quantity,
                    "estimated_value_per_coin_inr": float(c.estimated_value_per_coin_inr), "notes": c.notes or ""
                } for c in coins], columns=TEMPLATES_DICT['coin_collection']).to_excel(writer, sheet_name='coin_collection', index=False)
                print("Coins OK")

                pd.DataFrame([{"current_balance_inr": float(ppf.balance_inr), "source_institution": ppf.source_institution or "", 
                               "annual_interest_rate": float(ppf.annual_rate), 
                               "last_updated_date": ppf.last_updated.strftime("%d/%m/%Y") if getattr(ppf, 'last_updated', None) else ""}] if ppf else [], columns=TEMPLATES_DICT['ppf']).to_excel(writer, sheet_name='ppf', index=False)
                print("PPF OK")

                pd.DataFrame([{"current_balance_inr": float(epf.balance_inr), "employee_contribution_ytd": float(epf.employee_contribution_ytd), 
                               "employer_contribution_ytd": float(epf.employer_contribution_ytd), 
                               "last_updated_date": epf.last_updated.strftime("%d/%m/%Y") if getattr(epf, 'last_updated', None) else ""}] if epf else [], columns=TEMPLATES_DICT['epf']).to_excel(writer, sheet_name='epf', index=False)
                print("EPF OK")

                pd.DataFrame([{"institution_name": e.institution_name, "current_balance_inr": float(e.balance_inr), "notes": e.notes or ""} for e in efs], columns=TEMPLATES_DICT['emergency_fund']).to_excel(writer, sheet_name='emergency_fund', index=False)
                print("Emergency Fund OK")
                
                pd.DataFrame([{"bank_name": b.bank_name, "account_type": b.account_type, "balance_inr": float(b.balance_inr), 
                               "as_of_date": b.as_of_date.strftime("%d/%m/%Y") if getattr(b, 'as_of_date', None) else ""} for b in banks], columns=TEMPLATES_DICT['bank_balance']).to_excel(writer, sheet_name='bank_balance', index=False)
                print("Banks OK")
        except Exception as e:
            import traceback
            traceback.print_exc()

asyncio.run(test_download())
