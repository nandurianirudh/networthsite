"""Integrations router: Zerodha Kite Connect OAuth and sync status."""

from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from app.database import get_db
from app.dependencies import get_current_user
from app.models import User, KiteToken, KiteEquityHolding, KiteMFHolding
from app.schemas import IntegrationStatus
from app.config import get_settings
from app.encryption import encrypt, decrypt
import httpx

router = APIRouter(prefix="/integrations", tags=["Integrations"])
settings = get_settings()


@router.get("/status", response_model=list[IntegrationStatus])
async def integration_status(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    now = datetime.now(timezone.utc)
    kite_token = (await db.execute(select(KiteToken).where(KiteToken.user_id == current_user.id))).scalar_one_or_none()

    kite_connected = kite_token is not None
    kite_expired = (not kite_token) or (kite_token.expires_at.replace(tzinfo=timezone.utc) < now)
    kite_last_sync = kite_token.last_synced_at if kite_token else None

    # Build Kite OAuth URL
    kite_auth_url = None
    if settings.kite_api_key:
        kite_auth_url = f"https://kite.trade/connect/login?v=3&api_key={settings.kite_api_key}"

    return [
        IntegrationStatus(
            name="Zerodha Kite",
            connected=kite_connected and not kite_expired,
            token_expired=kite_expired,
            last_synced_at=kite_last_sync,
            auth_url=kite_auth_url,
        )
    ]


@router.get("/zerodha/auth")
async def zerodha_auth(current_user: User = Depends(get_current_user)):
    """Redirect user to Kite login page."""
    if not settings.kite_api_key:
        raise HTTPException(503, "Kite Connect API key not configured")
    url = f"https://kite.trade/connect/login?v=3&api_key={settings.kite_api_key}"
    return {"auth_url": url}


@router.get("/zerodha/callback")
async def zerodha_callback(
    request_token: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Exchange request_token for access_token and store encrypted."""
    import hashlib
    checksum_input = settings.kite_api_key + request_token + settings.kite_api_secret
    checksum = hashlib.sha256(checksum_input.encode()).hexdigest()

    async with httpx.AsyncClient() as client:
        response = await client.post(
            "https://api.kite.trade/session/token",
            data={
                "api_key": settings.kite_api_key,
                "request_token": request_token,
                "checksum": checksum,
            },
            headers={"X-Kite-Version": "3"},
        )

    if response.status_code != 200:
        raise HTTPException(400, f"Kite token exchange failed: {response.text}")

    data = response.json().get("data", {})
    access_token = data.get("access_token")
    if not access_token:
        raise HTTPException(400, "No access_token in Kite response")

    # Tokens expire at midnight every day IST
    expires_at = datetime.now(timezone.utc).replace(hour=18, minute=30, second=0) + timedelta(days=1)  # midnight IST = 18:30 UTC

    kite_token = (await db.execute(select(KiteToken).where(KiteToken.user_id == current_user.id))).scalar_one_or_none()
    if kite_token:
        kite_token.encrypted_access_token = encrypt(access_token)
        kite_token.expires_at = expires_at
    else:
        kite_token = KiteToken(
            user_id=current_user.id,
            encrypted_access_token=encrypt(access_token),
            expires_at=expires_at,
        )
        db.add(kite_token)

    await db.flush()
    return {"message": "Zerodha connected successfully"}


@router.post("/zerodha/sync")
async def zerodha_sync(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Manually trigger Zerodha holdings sync."""
    from app.integrations.kite import sync_kite_holdings
    result = await sync_kite_holdings(current_user.id, db)
    return result


@router.delete("/zerodha/disconnect")
async def zerodha_disconnect(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await db.execute(delete(KiteToken).where(KiteToken.user_id == current_user.id))
    await db.execute(delete(KiteEquityHolding).where(KiteEquityHolding.user_id == current_user.id))
    await db.execute(delete(KiteMFHolding).where(KiteMFHolding.user_id == current_user.id))
    return {"message": "Zerodha disconnected"}
