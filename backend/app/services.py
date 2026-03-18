"""
Business logic services: FD accrued interest, loan amortisation,
net worth snapshot writing, INR formatting.
"""

from datetime import date, datetime, timezone
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from app.models import (
    NetWorthSnapshot, FixedDeposit, PPFBalance, EPFBalance,
    EmergencyFund, BankAccount, CoinHolding, CryptoHolding,
    CryptoPrice, USEquityHolding, USEquityPrice, ForexRate,
    GoldPrice, GoldHolding, KiteEquityHolding, KiteMFHolding,
    Loan, CreditCard, CompoundingType
)


# ---------------------------------------------------------------------------
# Indian number formatting
# ---------------------------------------------------------------------------

def format_inr(amount: Decimal) -> str:
    """Format Decimal as Indian number system: e.g. 12345678 → ₹1,23,45,678"""
    amount_int = int(amount)
    is_negative = amount_int < 0
    s = str(abs(amount_int))
    if len(s) <= 3:
        result = s
    else:
        last3 = s[-3:]
        rest = s[:-3]
        groups = []
        while len(rest) > 2:
            groups.append(rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.append(rest)
        result = ",".join(reversed(groups)) + "," + last3
    return f"{'−' if is_negative else ''}₹{result}"


# ---------------------------------------------------------------------------
# FD Accrued Interest
# ---------------------------------------------------------------------------

def calculate_fd_current_value(fd: FixedDeposit, as_of: date | None = None) -> Decimal:
    """
    Calculate current value of an FD as of today (or a given date).
    Supports simple interest and quarterly/monthly/annual compounding.
    """
    today = as_of or date.today()
    elapsed_days = (today - fd.start_date).days
    if elapsed_days <= 0:
        return fd.principal_inr

    total_days = (fd.maturity_date - fd.start_date).days
    if total_days <= 0:
        return fd.principal_inr

    # Clamp to maturity
    elapsed_days = min(elapsed_days, total_days)
    t = Decimal(elapsed_days) / Decimal(365)
    r = fd.interest_rate / Decimal(100)
    P = fd.principal_inr

    if fd.compounding == CompoundingType.simple:
        return P * (1 + r * t)
    elif fd.compounding == CompoundingType.monthly:
        n = Decimal(12)
        months = Decimal(elapsed_days) / Decimal(30.4375)
        return P * (1 + r / n) ** months
    elif fd.compounding == CompoundingType.quarterly:
        n = Decimal(4)
        quarters = Decimal(elapsed_days) / Decimal(91.3125)
        return P * (1 + r / n) ** quarters
    else:  # annually
        return P * (1 + r) ** t


# ---------------------------------------------------------------------------
# Loan Amortisation
# ---------------------------------------------------------------------------

def calculate_amortisation(
    outstanding_principal: Decimal,
    annual_rate: Decimal,
    emi: Decimal,
    months: int,
) -> list[dict]:
    """
    Generate an amortisation schedule.
    Returns list of dicts with month, opening_balance, emi, principal, interest, closing_balance.
    """
    schedule = []
    monthly_rate = annual_rate / Decimal(100) / Decimal(12)
    balance = outstanding_principal

    for month in range(1, months + 1):
        if balance <= 0:
            break
        interest = (balance * monthly_rate).quantize(Decimal("0.01"))
        principal = min(emi - interest, balance)
        closing = balance - principal

        schedule.append({
            "month": month,
            "opening_balance": balance.quantize(Decimal("0.01")),
            "emi": emi.quantize(Decimal("0.01")),
            "principal": principal.quantize(Decimal("0.01")),
            "interest": interest.quantize(Decimal("0.01")),
            "closing_balance": max(closing, Decimal("0")).quantize(Decimal("0.01")),
        })
        balance = closing

    return schedule


def calculate_total_interest_remaining(
    outstanding_principal: Decimal,
    annual_rate: Decimal,
    emi: Decimal,
    months: int,
) -> Decimal:
    schedule = calculate_amortisation(outstanding_principal, annual_rate, emi, months)
    return sum(Decimal(row["interest"]) for row in schedule)


# ---------------------------------------------------------------------------
# Net Worth Snapshot
# ---------------------------------------------------------------------------

async def compute_and_save_snapshot(user_id: int, db: AsyncSession) -> NetWorthSnapshot:
    """
    Compute current net worth for a user and write/update today's snapshot.
    Called after uploads and by the nightly scheduler.
    """
    today = date.today()
    total_assets = Decimal("0")
    total_liabilities = Decimal("0")

    # --- FDs ---
    fds = (await db.execute(select(FixedDeposit).where(FixedDeposit.user_id == user_id))).scalars().all()
    for fd in fds:
        total_assets += calculate_fd_current_value(fd)

    # --- PPF ---
    ppf = (await db.execute(select(PPFBalance).where(PPFBalance.user_id == user_id))).scalar_one_or_none()
    if ppf:
        total_assets += ppf.balance_inr

    # --- EPF ---
    epf = (await db.execute(select(EPFBalance).where(EPFBalance.user_id == user_id))).scalar_one_or_none()
    if epf:
        total_assets += epf.balance_inr

    # --- Emergency Fund ---
    efs = (await db.execute(select(EmergencyFund).where(EmergencyFund.user_id == user_id))).scalars().all()
    total_assets += sum(ef.balance_inr for ef in efs)

    # --- Bank Accounts ---
    banks = (await db.execute(select(BankAccount).where(BankAccount.user_id == user_id))).scalars().all()
    total_assets += sum(b.balance_inr for b in banks)

    # --- Coin Collection ---
    coins = (await db.execute(select(CoinHolding).where(CoinHolding.user_id == user_id))).scalars().all()
    total_assets += sum(c.quantity * c.estimated_value_per_coin_inr for c in coins)

    # --- Crypto ---
    cryptos = (await db.execute(select(CryptoHolding).where(CryptoHolding.user_id == user_id))).scalars().all()
    if cryptos:
        coin_ids = [c.coin_id for c in cryptos]
        prices = (await db.execute(select(CryptoPrice).where(CryptoPrice.coin_id.in_(coin_ids)))).scalars().all()
        price_map = {p.coin_id: p.price_inr for p in prices}
        for ch in cryptos:
            if ch.coin_id in price_map:
                total_assets += ch.quantity * price_map[ch.coin_id]

    # --- US Equities ---
    forex = (await db.execute(select(ForexRate).where(ForexRate.currency_pair == "USDINR"))).scalar_one_or_none()
    usd_to_inr = forex.rate if forex else Decimal("83")  # fallback

    us_holdings = (await db.execute(select(USEquityHolding).where(USEquityHolding.user_id == user_id))).scalars().all()
    if us_holdings:
        tickers = [h.ticker for h in us_holdings]
        prices = (await db.execute(select(USEquityPrice).where(USEquityPrice.ticker.in_(tickers)))).scalars().all()
        price_map = {p.ticker: p.price_usd for p in prices}
        for uh in us_holdings:
            if uh.ticker in price_map:
                total_assets += uh.quantity * price_map[uh.ticker] * usd_to_inr

    # --- Gold ---
    gold_holding = (await db.execute(select(GoldHolding).where(GoldHolding.user_id == user_id))).scalar_one_or_none()
    if gold_holding:
        gold_price = (await db.execute(select(GoldPrice).order_by(GoldPrice.id.desc()).limit(1))).scalar_one_or_none()
        if gold_price:
            total_assets += gold_holding.weight_grams * gold_price.price_per_gram_inr

    # --- Kite Equities ---
    kite_eq = (await db.execute(select(KiteEquityHolding).where(KiteEquityHolding.user_id == user_id))).scalars().all()
    total_assets += sum(h.quantity * h.last_price for h in kite_eq)

    # --- Kite MF ---
    kite_mf = (await db.execute(select(KiteMFHolding).where(KiteMFHolding.user_id == user_id))).scalars().all()
    total_assets += sum(h.units * h.last_price for h in kite_mf)

    # --- Loans ---
    loans = (await db.execute(select(Loan).where(Loan.user_id == user_id))).scalars().all()
    total_liabilities += sum(l.outstanding_principal_inr for l in loans)

    # --- Credit Cards ---
    cards = (await db.execute(select(CreditCard).where(CreditCard.user_id == user_id))).scalars().all()
    total_liabilities += sum(c.outstanding_inr for c in cards)

    net_worth = total_assets - total_liabilities

    # Upsert today's snapshot
    existing = (await db.execute(
        select(NetWorthSnapshot).where(
            NetWorthSnapshot.user_id == user_id,
            NetWorthSnapshot.snapshot_date == today,
        )
    )).scalar_one_or_none()

    if existing:
        existing.total_assets_inr = total_assets.quantize(Decimal("0.01"))
        existing.total_liabilities_inr = total_liabilities.quantize(Decimal("0.01"))
        existing.net_worth_inr = net_worth.quantize(Decimal("0.01"))
        snapshot = existing
    else:
        snapshot = NetWorthSnapshot(
            user_id=user_id,
            snapshot_date=today,
            total_assets_inr=total_assets.quantize(Decimal("0.01")),
            total_liabilities_inr=total_liabilities.quantize(Decimal("0.01")),
            net_worth_inr=net_worth.quantize(Decimal("0.01")),
        )
        db.add(snapshot)

    await db.flush()
    return snapshot
