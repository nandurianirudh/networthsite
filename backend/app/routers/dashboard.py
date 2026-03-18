"""Dashboard router: net worth summary and historical chart data."""

from datetime import date, datetime, timezone
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.database import get_db
from app.dependencies import get_current_user
from app.models import (
    User, NetWorthSnapshot, FixedDeposit, PPFBalance, EPFBalance,
    EmergencyFund, BankAccount, CoinHolding, CryptoHolding, CryptoPrice,
    USEquityHolding, USEquityPrice, ForexRate, GoldPrice, GoldHolding,
    KiteEquityHolding, KiteMFHolding, Loan, CreditCard, KiteToken,
    RefreshTracker
)
from app.schemas import DashboardSummary, CategorySummary, NetWorthPoint
from app.services import calculate_fd_current_value, compute_and_save_snapshot

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


async def generate_user_summary(uid: int, db: AsyncSession) -> DashboardSummary:
    now = datetime.now(timezone.utc)
    today = date.today()

    # Helper to get latest snapshot for last_synced
    usd_to_inr = Decimal("83")
    forex = (await db.execute(select(ForexRate).where(ForexRate.currency_pair == "USDINR"))).scalar_one_or_none()
    if forex:
        usd_to_inr = forex.rate

    assets: list[CategorySummary] = []
    liabilities: list[CategorySummary] = []

    # --- Indian Equities (Kite) ---
    kite_eq = (await db.execute(select(KiteEquityHolding).where(KiteEquityHolding.user_id == uid))).scalars().all()
    kite_eq_val = sum(h.quantity * h.last_price for h in kite_eq)
    kite_synced = max((h.synced_at for h in kite_eq), default=None) if kite_eq else None
    assets.append(CategorySummary(category="indian_equities", label="Indian Equities", value_inr=kite_eq_val, last_synced=kite_synced))

    # --- Mutual Funds (Kite) ---
    kite_mf = (await db.execute(select(KiteMFHolding).where(KiteMFHolding.user_id == uid))).scalars().all()
    kite_mf_val = sum(h.units * h.last_price for h in kite_mf)
    mf_synced = max((h.synced_at for h in kite_mf), default=None) if kite_mf else None
    assets.append(CategorySummary(category="mutual_funds", label="Mutual Funds", value_inr=kite_mf_val, last_synced=mf_synced))

    # --- US Equities ---
    us_holdings = (await db.execute(select(USEquityHolding).where(USEquityHolding.user_id == uid))).scalars().all()
    us_val = Decimal("0")
    if us_holdings:
        tickers = [h.ticker for h in us_holdings]
        prices = (await db.execute(select(USEquityPrice).where(USEquityPrice.ticker.in_(tickers)))).scalars().all()
        price_map = {p.ticker: p.price_usd for p in prices}
        for uh in us_holdings:
            if uh.ticker in price_map:
                us_val += uh.quantity * price_map[uh.ticker] * usd_to_inr
    us_synced = forex.updated_at if forex else None
    assets.append(CategorySummary(category="us_equities", label="US Equities", value_inr=us_val, last_synced=us_synced))

    # --- Fixed Deposits ---
    fds = (await db.execute(select(FixedDeposit).where(FixedDeposit.user_id == uid))).scalars().all()
    fd_val = sum(calculate_fd_current_value(fd) for fd in fds)
    assets.append(CategorySummary(category="fixed_deposits", label="Fixed Deposits", value_inr=fd_val, last_synced=None))

    # --- PPF ---
    ppf = (await db.execute(select(PPFBalance).where(PPFBalance.user_id == uid))).scalar_one_or_none()
    assets.append(CategorySummary(category="ppf", label="PPF", value_inr=ppf.balance_inr if ppf else Decimal("0")))

    # --- EPF ---
    epf = (await db.execute(select(EPFBalance).where(EPFBalance.user_id == uid))).scalar_one_or_none()
    assets.append(CategorySummary(category="epf", label="EPF", value_inr=epf.balance_inr if epf else Decimal("0")))

    # --- Gold ---
    gold_h = (await db.execute(select(GoldHolding).where(GoldHolding.user_id == uid))).scalar_one_or_none()
    gold_p = (await db.execute(select(GoldPrice).order_by(GoldPrice.id.desc()).limit(1))).scalar_one_or_none()
    gold_val = (gold_h.weight_grams * gold_p.price_per_gram_inr) if gold_h and gold_p else Decimal("0")
    assets.append(CategorySummary(category="gold", label="Gold", value_inr=gold_val, last_synced=gold_p.updated_at if gold_p else None))

    # --- Crypto ---
    cryptos = (await db.execute(select(CryptoHolding).where(CryptoHolding.user_id == uid))).scalars().all()
    crypto_val = Decimal("0")
    crypto_synced = None
    if cryptos:
        coin_ids = [c.coin_id for c in cryptos]
        prices = (await db.execute(select(CryptoPrice).where(CryptoPrice.coin_id.in_(coin_ids)))).scalars().all()
        price_map = {p.coin_id: p for p in prices}
        for ch in cryptos:
            if ch.coin_id in price_map:
                crypto_val += ch.quantity * price_map[ch.coin_id].price_inr
                if price_map[ch.coin_id].updated_at:
                    crypto_synced = max(crypto_synced, price_map[ch.coin_id].updated_at) if crypto_synced else price_map[ch.coin_id].updated_at
    assets.append(CategorySummary(category="crypto", label="Cryptocurrency", value_inr=crypto_val, last_synced=crypto_synced))

    # --- Coin Collection ---
    coins = (await db.execute(select(CoinHolding).where(CoinHolding.user_id == uid))).scalars().all()
    coin_val = sum(c.quantity * c.estimated_value_per_coin_inr for c in coins)
    assets.append(CategorySummary(category="coin_collection", label="Coin Collection", value_inr=coin_val))

    # --- Emergency Fund ---
    efs = (await db.execute(select(EmergencyFund).where(EmergencyFund.user_id == uid))).scalars().all()
    ef_val = sum(ef.balance_inr for ef in efs)
    assets.append(CategorySummary(category="emergency_fund", label="Emergency Fund", value_inr=ef_val))

    # --- Bank Balance ---
    banks = (await db.execute(select(BankAccount).where(BankAccount.user_id == uid))).scalars().all()
    bank_val = sum(b.balance_inr for b in banks)
    assets.append(CategorySummary(category="bank_balance", label="Bank Balance", value_inr=bank_val))

    # --- Liabilities: Loans ---
    loans = (await db.execute(select(Loan).where(Loan.user_id == uid))).scalars().all()
    loan_val = sum(l.outstanding_principal_inr for l in loans)
    liabilities.append(CategorySummary(category="loans", label="Loans", value_inr=loan_val))

    # --- Liabilities: Credit Cards ---
    cards = (await db.execute(select(CreditCard).where(CreditCard.user_id == uid))).scalars().all()
    card_val = sum(c.outstanding_inr for c in cards)
    liabilities.append(CategorySummary(category="credit_cards", label="Credit Cards", value_inr=card_val))

    # Totals
    total_assets = sum(a.value_inr for a in assets)
    total_liabilities = sum(l.value_inr for l in liabilities)

    # Kite token expired?
    kite_token = (await db.execute(select(KiteToken).where(KiteToken.user_id == uid))).scalar_one_or_none()
    token_expired = (not kite_token) or (kite_token.expires_at < now)

    # Refresh count today
    rt = (await db.execute(
        select(RefreshTracker).where(RefreshTracker.user_id == uid, RefreshTracker.refresh_date == today)
    )).scalar_one_or_none()
    refresh_count = rt.count if rt else 0

    return DashboardSummary(
        total_assets_inr=total_assets.quantize(Decimal("0.01")),
        total_liabilities_inr=total_liabilities.quantize(Decimal("0.01")),
        net_worth_inr=(total_assets - total_liabilities).quantize(Decimal("0.01")),
        assets=assets,
        liabilities=liabilities,
        kite_token_expired=token_expired,
        refresh_count_today=refresh_count,
    )


@router.get("/summary", response_model=DashboardSummary)
async def get_summary(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await generate_user_summary(current_user.id, db)


@router.get("/history", response_model=list[NetWorthPoint])
async def get_history(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    rows = (await db.execute(
        select(NetWorthSnapshot)
        .where(NetWorthSnapshot.user_id == current_user.id)
        .order_by(NetWorthSnapshot.snapshot_date.asc())
    )).scalars().all()

    return [
        NetWorthPoint(
            snapshot_date=r.snapshot_date,
            net_worth_inr=r.net_worth_inr,
            total_assets_inr=r.total_assets_inr,
            total_liabilities_inr=r.total_liabilities_inr,
        )
        for r in rows
    ]


@router.post("/refresh")
async def manual_refresh(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Trigger a manual net worth recompute. Rate limited to 3x per day."""
    today = date.today()
    rt = (await db.execute(
        select(RefreshTracker).where(
            RefreshTracker.user_id == current_user.id,
            RefreshTracker.refresh_date == today
        )
    )).scalar_one_or_none()

    if rt:
        if rt.count >= 3:
            raise HTTPException(status_code=429, detail="Daily refresh limit (3) reached. Try again tomorrow.")
        rt.count += 1
    else:
        rt = RefreshTracker(user_id=current_user.id, refresh_date=today, count=1)
        db.add(rt)

    await compute_and_save_snapshot(current_user.id, db)
    return {"message": "Net worth refreshed", "refreshes_today": rt.count}
