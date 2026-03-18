"""CoinGecko API integration — daily crypto price refresh in INR."""

from decimal import Decimal
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import httpx

from app.models import CryptoHolding, CryptoPrice
from app.config import get_settings

settings = get_settings()
COINGECKO_BASE = "https://api.coingecko.com/api/v3"


async def refresh_crypto_prices(db: AsyncSession) -> dict:
    """Fetch live INR prices for all coins held by any user."""
    # Get all unique coin IDs
    rows = (await db.execute(select(CryptoHolding.coin_id).distinct())).scalars().all()
    if not rows:
        return {"status": "no_holdings", "updated": 0}

    coin_ids = ",".join(set(rows))
    headers = {}
    if settings.coingecko_api_key:
        headers["x-cg-demo-api-key"] = settings.coingecko_api_key

    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.get(
            f"{COINGECKO_BASE}/simple/price",
            params={"ids": coin_ids, "vs_currencies": "inr,usd"},
            headers=headers,
        )

    if response.status_code != 200:
        return {"status": "error", "detail": response.text}

    data = response.json()
    now = datetime.now(timezone.utc)
    updated = 0

    for coin_id, prices in data.items():
        price_inr = prices.get("inr")
        price_usd = prices.get("usd")
        if price_inr is None:
            continue

        existing = (await db.execute(select(CryptoPrice).where(CryptoPrice.coin_id == coin_id))).scalar_one_or_none()
        if existing:
            existing.price_inr = Decimal(str(price_inr))
            existing.price_usd = Decimal(str(price_usd)) if price_usd else None
            existing.updated_at = now
        else:
            db.add(CryptoPrice(
                coin_id=coin_id,
                price_inr=Decimal(str(price_inr)),
                price_usd=Decimal(str(price_usd)) if price_usd else None,
                updated_at=now,
            ))
        updated += 1

    await db.flush()
    return {"status": "ok", "updated": updated}
