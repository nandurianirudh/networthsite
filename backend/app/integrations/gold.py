"""Gold price integration — GoldAPI.io (free tier: 1 req/hr)."""

from decimal import Decimal
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
import httpx

from app.models import GoldPrice
from app.config import get_settings

settings = get_settings()


async def refresh_gold_price(db: AsyncSession) -> dict:
    """
    Fetch current gold price per gram in INR.
    Uses GoldAPI.io. Free tier: 1 request/hour.
    XAU prices are per troy ounce. 1 troy oz = 31.1035 grams.
    """
    if not settings.gold_api_key:
        return {"status": "skipped", "reason": "GOLD_API_KEY not configured"}

    async with httpx.AsyncClient(timeout=15) as client:
        response = await client.get(
            "https://www.goldapi.io/api/XAU/INR",
            headers={"x-access-token": settings.gold_api_key},
        )

    if response.status_code != 200:
        return {"status": "error", "detail": response.text}

    data = response.json()
    price_per_oz_inr = data.get("price")
    if not price_per_oz_inr:
        return {"status": "error", "detail": "No price in response"}

    price_per_gram_inr = Decimal(str(price_per_oz_inr)) / Decimal("31.1035")
    now = datetime.now(timezone.utc)

    gp = GoldPrice(price_per_gram_inr=price_per_gram_inr.quantize(Decimal("0.01")), updated_at=now)
    db.add(gp)
    await db.flush()
    return {"status": "ok", "price_per_gram_inr": float(gp.price_per_gram_inr)}
