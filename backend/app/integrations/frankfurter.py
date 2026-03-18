"""Frankfurter.app integration — free USD/INR forex rate, no API key needed."""

from decimal import Decimal
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import httpx

from app.models import ForexRate


async def refresh_forex_rate(db: AsyncSession) -> dict:
    """Fetch current USD/INR rate from Frankfurter.app (free, no key)."""
    async with httpx.AsyncClient(timeout=15) as client:
        response = await client.get(
            "https://api.frankfurter.app/latest",
            params={"from": "USD", "to": "INR"},
        )

    if response.status_code != 200:
        return {"status": "error", "detail": response.text}

    data = response.json()
    inr_rate = data.get("rates", {}).get("INR")
    if not inr_rate:
        return {"status": "error", "detail": "INR rate not in response"}

    now = datetime.now(timezone.utc)
    existing = (await db.execute(select(ForexRate).where(ForexRate.currency_pair == "USDINR"))).scalar_one_or_none()
    if existing:
        existing.rate = Decimal(str(inr_rate))
        existing.updated_at = now
    else:
        db.add(ForexRate(currency_pair="USDINR", rate=Decimal(str(inr_rate)), updated_at=now))

    await db.flush()
    return {"status": "ok", "USDINR": inr_rate}
