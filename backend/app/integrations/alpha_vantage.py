"""Alpha Vantage integration — EOD US stock prices."""

from decimal import Decimal
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import httpx

from app.models import USEquityHolding, USEquityPrice
from app.config import get_settings

settings = get_settings()
AV_BASE = "https://www.alphavantage.co/query"


async def refresh_us_equity_prices(db: AsyncSession) -> dict:
    """
    Fetch EOD prices for all US tickers held by any user.
    Alpha Vantage free tier: 25 req/day — sufficient for personal portfolio.
    """
    if not settings.alpha_vantage_key:
        return {"status": "skipped", "reason": "ALPHA_VANTAGE_KEY not configured"}

    tickers = (await db.execute(select(USEquityHolding.ticker).distinct())).scalars().all()
    if not tickers:
        return {"status": "no_holdings", "updated": 0}

    updated = 0
    errors = []
    now = datetime.now(timezone.utc)

    async with httpx.AsyncClient(timeout=30) as client:
        for ticker in set(tickers):
            response = await client.get(
                AV_BASE,
                params={
                    "function": "GLOBAL_QUOTE",
                    "symbol": ticker,
                    "apikey": settings.alpha_vantage_key,
                },
            )
            if response.status_code != 200:
                errors.append(f"{ticker}: HTTP {response.status_code}")
                continue

            data = response.json().get("Global Quote", {})
            price_str = data.get("05. price")
            if not price_str:
                errors.append(f"{ticker}: no price in response")
                continue

            existing = (await db.execute(select(USEquityPrice).where(USEquityPrice.ticker == ticker))).scalar_one_or_none()
            if existing:
                existing.price_usd = Decimal(price_str)
                existing.updated_at = now
            else:
                db.add(USEquityPrice(ticker=ticker, price_usd=Decimal(price_str), updated_at=now))
            updated += 1

    await db.flush()
    return {"status": "ok", "updated": updated, "errors": errors}
