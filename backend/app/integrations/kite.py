"""Zerodha Kite Connect integration — sync EOD holdings."""

from datetime import datetime, timezone
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
import httpx

from app.models import KiteToken, KiteEquityHolding, KiteMFHolding, User
from app.encryption import decrypt
from app.config import get_settings

settings = get_settings()

KITE_BASE = "https://api.kite.trade"


async def _get_access_token(user_id: int, db: AsyncSession) -> str | None:
    now = datetime.now(timezone.utc)
    token_row = (await db.execute(select(KiteToken).where(KiteToken.user_id == user_id))).scalar_one_or_none()
    if not token_row:
        return None
    if token_row.expires_at.replace(tzinfo=timezone.utc) < now:
        return None  # Token expired — user must reconnect
    return decrypt(token_row.encrypted_access_token)


async def sync_kite_holdings(user_id: int, db: AsyncSession) -> dict:
    access_token = await _get_access_token(user_id, db)
    if not access_token:
        return {"error": "Kite token expired or not connected. Please reconnect."}

    headers = {
        "X-Kite-Version": "3",
        "Authorization": f"token {settings.kite_api_key}:{access_token}",
    }

    async with httpx.AsyncClient(timeout=30) as client:
        # Fetch equity holdings
        eq_resp = await client.get(f"{KITE_BASE}/portfolio/holdings", headers=headers)
        mf_resp = await client.get(f"{KITE_BASE}/mf/holdings", headers=headers)

    synced_at = datetime.now(timezone.utc)

    # --- Equity holdings ---
    if eq_resp.status_code == 200:
        await db.execute(delete(KiteEquityHolding).where(KiteEquityHolding.user_id == user_id))
        for h in eq_resp.json().get("data", []):
            holding = KiteEquityHolding(
                user_id=user_id,
                tradingsymbol=h["tradingsymbol"],
                exchange=h["exchange"],
                quantity=int(h["quantity"]),
                average_price=Decimal(str(h["average_price"])),
                last_price=Decimal(str(h["last_price"])),
                pnl=Decimal(str(h["pnl"])),
                synced_at=synced_at,
            )
            db.add(holding)

    # --- MF holdings ---
    if mf_resp.status_code == 200:
        await db.execute(delete(KiteMFHolding).where(KiteMFHolding.user_id == user_id))
        for h in mf_resp.json().get("data", []):
            holding = KiteMFHolding(
                user_id=user_id,
                tradingsymbol=h.get("tradingsymbol", ""),
                fund_name=h.get("fund", ""),
                units=Decimal(str(h["quantity"])),
                average_price=Decimal(str(h["average_price"])),
                last_price=Decimal(str(h["last_price"])),
                pnl=Decimal(str(h["pnl"])),
                synced_at=synced_at,
            )
            db.add(holding)

    # Update last_synced_at on KiteToken
    token_row = (await db.execute(select(KiteToken).where(KiteToken.user_id == user_id))).scalar_one_or_none()
    if token_row:
        token_row.last_synced_at = synced_at

    await db.flush()
    return {
        "equities_synced": eq_resp.status_code == 200,
        "mf_synced": mf_resp.status_code == 200,
        "synced_at": synced_at.isoformat(),
    }
