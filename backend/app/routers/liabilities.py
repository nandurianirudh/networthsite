"""Liabilities router: loans with amortisation, credit cards."""

from datetime import date
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from app.database import get_db
from app.dependencies import get_current_user
from app.models import User, Loan, CreditCard
from app.schemas import LoanCreate, LoanOut, AmortisationRow, CreditCardCreate, CreditCardOut
from app.services import calculate_amortisation, calculate_total_interest_remaining

router = APIRouter(prefix="/liabilities", tags=["Liabilities"])


@router.get("/loans", response_model=list[LoanOut])
async def list_loans(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    loans = (await db.execute(select(Loan).where(Loan.user_id == current_user.id))).scalars().all()
    return [
        LoanOut(
            **{k: getattr(l, k) for k in LoanCreate.model_fields},
            id=l.id,
            total_interest_remaining=calculate_total_interest_remaining(
                l.outstanding_principal_inr, l.interest_rate, l.emi_inr, l.remaining_tenure_months
            ).quantize(Decimal("0.01")),
        )
        for l in loans
    ]


@router.post("/loans", response_model=LoanOut, status_code=201)
async def create_loan(body: LoanCreate, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    loan = Loan(user_id=current_user.id, **body.model_dump())
    db.add(loan)
    await db.flush()
    return LoanOut(
        **body.model_dump(),
        id=loan.id,
        total_interest_remaining=calculate_total_interest_remaining(
            body.outstanding_principal_inr, body.interest_rate, body.emi_inr, body.remaining_tenure_months
        ).quantize(Decimal("0.01")),
    )


@router.put("/loans/{loan_id}", response_model=LoanOut)
async def update_loan(loan_id: int, body: LoanCreate, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    loan = (await db.execute(select(Loan).where(Loan.id == loan_id, Loan.user_id == current_user.id))).scalar_one_or_none()
    if not loan:
        raise HTTPException(404, "Loan not found")
    for k, v in body.model_dump().items():
        setattr(loan, k, v)
    await db.flush()
    return LoanOut(
        **body.model_dump(),
        id=loan.id,
        total_interest_remaining=calculate_total_interest_remaining(
            body.outstanding_principal_inr, body.interest_rate, body.emi_inr, body.remaining_tenure_months
        ).quantize(Decimal("0.01")),
    )


@router.delete("/loans/{loan_id}", status_code=204)
async def delete_loan(loan_id: int, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await db.execute(delete(Loan).where(Loan.id == loan_id, Loan.user_id == current_user.id))


@router.get("/loans/{loan_id}/amortisation", response_model=list[AmortisationRow])
async def amortisation(loan_id: int, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    loan = (await db.execute(select(Loan).where(Loan.id == loan_id, Loan.user_id == current_user.id))).scalar_one_or_none()
    if not loan:
        raise HTTPException(404, "Loan not found")
    schedule = calculate_amortisation(
        loan.outstanding_principal_inr, loan.interest_rate, loan.emi_inr, loan.remaining_tenure_months
    )
    return [AmortisationRow(**row) for row in schedule]


@router.get("/credit-cards", response_model=list[CreditCardOut])
async def list_cards(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    cards = (await db.execute(select(CreditCard).where(CreditCard.user_id == current_user.id))).scalars().all()
    result = []
    for c in cards:
        days_to_due = (c.payment_due_date - date.today()).days if c.payment_due_date else None
        util = (c.outstanding_inr / c.credit_limit_inr * 100).quantize(Decimal("0.1")) if c.credit_limit_inr else None
        result.append(CreditCardOut(
            card_name=c.card_name, issuer=c.issuer, outstanding_inr=c.outstanding_inr,
            credit_limit_inr=c.credit_limit_inr, payment_due_date=c.payment_due_date,
            id=c.id, days_to_due=days_to_due, utilisation_pct=util,
        ))
    return result


@router.post("/credit-cards", response_model=CreditCardOut, status_code=201)
async def create_card(body: CreditCardCreate, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    c = CreditCard(user_id=current_user.id, **body.model_dump())
    db.add(c)
    await db.flush()
    return CreditCardOut(**body.model_dump(), id=c.id)


@router.put("/credit-cards/{card_id}", response_model=CreditCardOut)
async def update_card(card_id: int, body: CreditCardCreate, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    c = (await db.execute(select(CreditCard).where(CreditCard.id == card_id, CreditCard.user_id == current_user.id))).scalar_one_or_none()
    if not c:
        raise HTTPException(404, "Card not found")
    for k, v in body.model_dump().items():
        setattr(c, k, v)
    await db.flush()
    return CreditCardOut(**body.model_dump(), id=c.id)


@router.delete("/credit-cards/{card_id}", status_code=204)
async def delete_card(card_id: int, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await db.execute(delete(CreditCard).where(CreditCard.id == card_id, CreditCard.user_id == current_user.id))
