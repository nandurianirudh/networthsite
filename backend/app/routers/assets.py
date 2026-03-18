"""Assets router: FDs, crypto, US equities, gold, PPF, EPF, bank, coins, emergency fund."""

from datetime import date
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from app.database import get_db
from app.dependencies import get_current_user
from app.models import (
    User, FixedDeposit, PPFBalance, EPFBalance, EmergencyFund,
    BankAccount, CoinHolding, CryptoHolding, CryptoPrice,
    USEquityHolding, USEquityPrice, ForexRate, GoldHolding, GoldPrice
)
from app.schemas import (
    FDCreate, FDOut, PPFUpdate, EPFUpdate,
    EmergencyFundCreate, EmergencyFundOut,
    BankAccountCreate, BankAccountOut,
    CoinHoldingCreate, CoinHoldingOut,
    CryptoHoldingCreate, CryptoHoldingOut,
    USEquityHoldingCreate, USEquityHoldingOut,
    GoldHoldingUpdate, GoldOut,
)
from app.services import calculate_fd_current_value

router = APIRouter(prefix="/assets", tags=["Assets"])


# ─── Fixed Deposits ───────────────────────────────────────────────────────────

@router.get("/fds", response_model=list[FDOut])
async def list_fds(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    fds = (await db.execute(select(FixedDeposit).where(FixedDeposit.user_id == current_user.id).order_by(FixedDeposit.maturity_date))).scalars().all()
    return [
        FDOut(
            **{k: getattr(fd, k) for k in FDCreate.model_fields},
            id=fd.id,
            current_value_inr=calculate_fd_current_value(fd).quantize(Decimal("0.01")),
            days_to_maturity=(fd.maturity_date - date.today()).days,
        )
        for fd in fds
    ]


@router.post("/fds", response_model=FDOut, status_code=201)
async def create_fd(body: FDCreate, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    fd = FixedDeposit(user_id=current_user.id, **body.model_dump())
    db.add(fd)
    await db.flush()
    return FDOut(
        **body.model_dump(),
        id=fd.id,
        current_value_inr=calculate_fd_current_value(fd).quantize(Decimal("0.01")),
        days_to_maturity=(fd.maturity_date - date.today()).days,
    )


@router.put("/fds/{fd_id}", response_model=FDOut)
async def update_fd(fd_id: int, body: FDCreate, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    fd = (await db.execute(select(FixedDeposit).where(FixedDeposit.id == fd_id, FixedDeposit.user_id == current_user.id))).scalar_one_or_none()
    if not fd:
        raise HTTPException(404, "FD not found")
    for k, v in body.model_dump().items():
        setattr(fd, k, v)
    await db.flush()
    return FDOut(
        **body.model_dump(),
        id=fd.id,
        current_value_inr=calculate_fd_current_value(fd).quantize(Decimal("0.01")),
        days_to_maturity=(fd.maturity_date - date.today()).days,
    )


@router.delete("/fds/{fd_id}", status_code=204)
async def delete_fd(fd_id: int, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    result = await db.execute(delete(FixedDeposit).where(FixedDeposit.id == fd_id, FixedDeposit.user_id == current_user.id))
    if result.rowcount == 0:
        raise HTTPException(404, "FD not found")


# ─── PPF ─────────────────────────────────────────────────────────────────────

@router.get("/ppf")
async def get_ppf(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    ppf = (await db.execute(select(PPFBalance).where(PPFBalance.user_id == current_user.id))).scalar_one_or_none()
    return ppf or {}


@router.put("/ppf")
async def upsert_ppf(body: PPFUpdate, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    ppf = (await db.execute(select(PPFBalance).where(PPFBalance.user_id == current_user.id))).scalar_one_or_none()
    if ppf:
        for k, v in body.model_dump().items():
            setattr(ppf, k, v)
    else:
        ppf = PPFBalance(user_id=current_user.id, **body.model_dump())
        db.add(ppf)
    await db.flush()
    return ppf


# ─── EPF ─────────────────────────────────────────────────────────────────────

@router.get("/epf")
async def get_epf(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    epf = (await db.execute(select(EPFBalance).where(EPFBalance.user_id == current_user.id))).scalar_one_or_none()
    return epf or {}


@router.put("/epf")
async def upsert_epf(body: EPFUpdate, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    epf = (await db.execute(select(EPFBalance).where(EPFBalance.user_id == current_user.id))).scalar_one_or_none()
    if epf:
        for k, v in body.model_dump().items():
            setattr(epf, k, v)
    else:
        epf = EPFBalance(user_id=current_user.id, **body.model_dump())
        db.add(epf)
    await db.flush()
    return epf


# ─── Emergency Fund ───────────────────────────────────────────────────────────

@router.get("/emergency-fund", response_model=list[EmergencyFundOut])
async def list_ef(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    return (await db.execute(select(EmergencyFund).where(EmergencyFund.user_id == current_user.id))).scalars().all()


@router.post("/emergency-fund", response_model=EmergencyFundOut, status_code=201)
async def create_ef(body: EmergencyFundCreate, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    ef = EmergencyFund(user_id=current_user.id, **body.model_dump())
    db.add(ef)
    await db.flush()
    return ef


@router.delete("/emergency-fund/{ef_id}", status_code=204)
async def delete_ef(ef_id: int, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await db.execute(delete(EmergencyFund).where(EmergencyFund.id == ef_id, EmergencyFund.user_id == current_user.id))


# ─── Bank Accounts ────────────────────────────────────────────────────────────

@router.get("/bank", response_model=list[BankAccountOut])
async def list_banks(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    return (await db.execute(select(BankAccount).where(BankAccount.user_id == current_user.id))).scalars().all()


@router.post("/bank", response_model=BankAccountOut, status_code=201)
async def create_bank(body: BankAccountCreate, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    b = BankAccount(user_id=current_user.id, **body.model_dump())
    db.add(b)
    await db.flush()
    return b


@router.delete("/bank/{bank_id}", status_code=204)
async def delete_bank(bank_id: int, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await db.execute(delete(BankAccount).where(BankAccount.id == bank_id, BankAccount.user_id == current_user.id))


# ─── Coin Collection ──────────────────────────────────────────────────────────

@router.get("/coins", response_model=list[CoinHoldingOut])
async def list_coins(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    coins = (await db.execute(select(CoinHolding).where(CoinHolding.user_id == current_user.id))).scalars().all()
    return [CoinHoldingOut(**{k: getattr(c, k) for k in CoinHoldingCreate.model_fields}, id=c.id, total_value_inr=c.quantity * c.estimated_value_per_coin_inr) for c in coins]


@router.post("/coins", response_model=CoinHoldingOut, status_code=201)
async def create_coin(body: CoinHoldingCreate, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    c = CoinHolding(user_id=current_user.id, **body.model_dump())
    db.add(c)
    await db.flush()
    return CoinHoldingOut(**body.model_dump(), id=c.id, total_value_inr=body.quantity * body.estimated_value_per_coin_inr)


@router.delete("/coins/{coin_id}", status_code=204)
async def delete_coin(coin_id: int, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await db.execute(delete(CoinHolding).where(CoinHolding.id == coin_id, CoinHolding.user_id == current_user.id))


# ─── Cryptocurrency ───────────────────────────────────────────────────────────

@router.get("/crypto", response_model=list[CryptoHoldingOut])
async def list_crypto(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    holdings = (await db.execute(select(CryptoHolding).where(CryptoHolding.user_id == current_user.id))).scalars().all()
    result = []
    if holdings:
        coin_ids = [h.coin_id for h in holdings]
        prices = (await db.execute(select(CryptoPrice).where(CryptoPrice.coin_id.in_(coin_ids)))).scalars().all()
        price_map = {p.coin_id: p.price_inr for p in prices}
        for h in holdings:
            current_price = price_map.get(h.coin_id)
            current_value = (h.quantity * current_price).quantize(Decimal("0.01")) if current_price else None
            pnl_inr = None
            pnl_pct = None
            if current_value and h.avg_buy_price_inr:
                cost = h.quantity * h.avg_buy_price_inr
                pnl_inr = (current_value - cost).quantize(Decimal("0.01"))
                pnl_pct = ((pnl_inr / cost) * 100).quantize(Decimal("0.01")) if cost else None
            result.append(CryptoHoldingOut(
                coin_id=h.coin_id, ticker=h.ticker, coin_name=h.coin_name,
                quantity=h.quantity, avg_buy_price_inr=h.avg_buy_price_inr,
                id=h.id, current_price_inr=current_price,
                current_value_inr=current_value, pnl_inr=pnl_inr, pnl_pct=pnl_pct,
            ))
    return result


@router.post("/crypto", response_model=CryptoHoldingOut, status_code=201)
async def create_crypto(body: CryptoHoldingCreate, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    ch = CryptoHolding(user_id=current_user.id, **body.model_dump())
    db.add(ch)
    await db.flush()
    return CryptoHoldingOut(**body.model_dump(), id=ch.id)


@router.put("/crypto/{holding_id}", response_model=CryptoHoldingOut)
async def update_crypto(holding_id: int, body: CryptoHoldingCreate, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    ch = (await db.execute(select(CryptoHolding).where(CryptoHolding.id == holding_id, CryptoHolding.user_id == current_user.id))).scalar_one_or_none()
    if not ch:
        raise HTTPException(404, "Holding not found")
    for k, v in body.model_dump().items():
        setattr(ch, k, v)
    await db.flush()
    return CryptoHoldingOut(**body.model_dump(), id=ch.id)


@router.delete("/crypto/{holding_id}", status_code=204)
async def delete_crypto(holding_id: int, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await db.execute(delete(CryptoHolding).where(CryptoHolding.id == holding_id, CryptoHolding.user_id == current_user.id))


# ─── US Equities ──────────────────────────────────────────────────────────────

@router.get("/us-equities", response_model=list[USEquityHoldingOut])
async def list_us(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    forex = (await db.execute(select(ForexRate).where(ForexRate.currency_pair == "USDINR"))).scalar_one_or_none()
    usd_to_inr = forex.rate if forex else Decimal("83")
    holdings = (await db.execute(select(USEquityHolding).where(USEquityHolding.user_id == current_user.id))).scalars().all()
    result = []
    if holdings:
        tickers = [h.ticker for h in holdings]
        prices = (await db.execute(select(USEquityPrice).where(USEquityPrice.ticker.in_(tickers)))).scalars().all()
        price_map = {p.ticker: p.price_usd for p in prices}
        for uh in holdings:
            current_price_usd = price_map.get(uh.ticker)
            current_value_inr = (uh.quantity * current_price_usd * usd_to_inr).quantize(Decimal("0.01")) if current_price_usd else None
            pnl_inr = None
            if current_value_inr and uh.avg_buy_price_usd:
                cost_inr = uh.quantity * uh.avg_buy_price_usd * usd_to_inr
                pnl_inr = (current_value_inr - cost_inr).quantize(Decimal("0.01"))
            result.append(USEquityHoldingOut(
                ticker=uh.ticker, quantity=uh.quantity, avg_buy_price_usd=uh.avg_buy_price_usd, notes=uh.notes,
                id=uh.id, current_price_usd=current_price_usd, current_value_inr=current_value_inr, pnl_inr=pnl_inr,
            ))
    return result


@router.post("/us-equities", response_model=USEquityHoldingOut, status_code=201)
async def create_us(body: USEquityHoldingCreate, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    uh = USEquityHolding(user_id=current_user.id, **body.model_dump())
    db.add(uh)
    await db.flush()
    return USEquityHoldingOut(**body.model_dump(), id=uh.id)


@router.delete("/us-equities/{holding_id}", status_code=204)
async def delete_us(holding_id: int, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await db.execute(delete(USEquityHolding).where(USEquityHolding.id == holding_id, USEquityHolding.user_id == current_user.id))


# ─── Gold ─────────────────────────────────────────────────────────────────────

@router.get("/gold", response_model=GoldOut)
async def get_gold(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    gh = (await db.execute(select(GoldHolding).where(GoldHolding.user_id == current_user.id))).scalar_one_or_none()
    gp = (await db.execute(select(GoldPrice).order_by(GoldPrice.id.desc()).limit(1))).scalar_one_or_none()
    if not gh:
        return GoldOut(weight_grams=Decimal("0"))
    val = (gh.weight_grams * gp.price_per_gram_inr).quantize(Decimal("0.01")) if gp else None
    return GoldOut(weight_grams=gh.weight_grams, price_per_gram_inr=gp.price_per_gram_inr if gp else None, current_value_inr=val, last_updated=gp.updated_at if gp else None)


@router.put("/gold", response_model=GoldOut)
async def upsert_gold(body: GoldHoldingUpdate, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    gh = (await db.execute(select(GoldHolding).where(GoldHolding.user_id == current_user.id))).scalar_one_or_none()
    if gh:
        gh.weight_grams = body.weight_grams
        gh.notes = body.notes
    else:
        gh = GoldHolding(user_id=current_user.id, **body.model_dump())
        db.add(gh)
    await db.flush()
    gp = (await db.execute(select(GoldPrice).order_by(GoldPrice.id.desc()).limit(1))).scalar_one_or_none()
    val = (gh.weight_grams * gp.price_per_gram_inr).quantize(Decimal("0.01")) if gp else None
    return GoldOut(weight_grams=gh.weight_grams, price_per_gram_inr=gp.price_per_gram_inr if gp else None, current_value_inr=val, last_updated=gp.updated_at if gp else None)
