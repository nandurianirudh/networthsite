"""Alerts router: FD maturity, credit card due alerts, alert config."""

from datetime import date, datetime, timezone, timedelta
from decimal import Decimal
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.dependencies import get_current_user
from app.models import (
    User, FixedDeposit, CreditCard, NetWorthSnapshot,
    AlertConfig, AlertLog, AlertType
)
from app.schemas import AlertConfigUpdate, AlertLogOut
from app.config import get_settings
import resend

router = APIRouter(prefix="/alerts", tags=["Alerts"])
settings = get_settings()


@router.get("/", response_model=list[AlertLogOut])
async def list_alerts(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    rows = (await db.execute(
        select(AlertLog)
        .where(AlertLog.user_id == current_user.id)
        .order_by(AlertLog.triggered_at.desc())
        .limit(50)
    )).scalars().all()
    return rows


@router.put("/config")
async def update_config(
    body: AlertConfigUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    config = (await db.execute(
        select(AlertConfig).where(
            AlertConfig.user_id == current_user.id,
            AlertConfig.alert_type == body.alert_type
        )
    )).scalar_one_or_none()

    if config:
        config.enabled = body.enabled
        config.threshold_value = body.threshold_value
        config.threshold_days = body.threshold_days
    else:
        config = AlertConfig(user_id=current_user.id, **body.model_dump())
        db.add(config)

    return {"message": "Alert config updated"}


@router.post("/{alert_id}/acknowledge")
async def acknowledge_alert(
    alert_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    alert = (await db.execute(
        select(AlertLog).where(AlertLog.id == alert_id, AlertLog.user_id == current_user.id)
    )).scalar_one_or_none()
    if alert:
        alert.acknowledged = True
    return {"message": "Acknowledged"}


import logging

logger = logging.getLogger(__name__)

async def _send_email(to: str, subject: str, html: str):
    """Send email via Resend."""
    if not settings.resend_api_key:
        logger.warning(f"Email not sent (no Resend API key): {subject} -> {to}")
        return  # Email not configured — skip silently in dev
    
    try:
        resend.api_key = settings.resend_api_key
        resend.Emails.send({
            "from": settings.resend_from_email or "onboarding@resend.dev",
            "to": to,
            "subject": subject,
            "html": html,
        })
    except Exception as e:
        logger.error(f"Failed to send email to {to}: {e}")


async def check_and_send_alerts(user_id: int, db: AsyncSession):
    """
    Check all alert conditions for a user.
    Called by the scheduler daily at 10 AM IST.
    """
    user = (await db.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    if not user:
        return

    today = date.today()

    # --- FD Maturity Alert (30 days) ---
    fd_config = (await db.execute(
        select(AlertConfig).where(
            AlertConfig.user_id == user_id,
            AlertConfig.alert_type == AlertType.fd_maturity,
            AlertConfig.enabled == True,
        )
    )).scalar_one_or_none()
    alert_days = fd_config.threshold_days if fd_config and fd_config.threshold_days else 30

    fds = (await db.execute(select(FixedDeposit).where(FixedDeposit.user_id == user_id))).scalars().all()
    for fd in fds:
        days_left = (fd.maturity_date - today).days
        if 0 < days_left <= alert_days:
            # Avoid duplicate alerts: check if we sent one in the last 3 days
            recent = (await db.execute(
                select(AlertLog).where(
                    AlertLog.user_id == user_id,
                    AlertLog.alert_type == AlertType.fd_maturity,
                    AlertLog.triggered_at >= datetime.now(timezone.utc) - timedelta(days=3),
                )
            )).first()
            if not recent:
                message = f"FD at {fd.bank_name} (₹{fd.principal_inr:,.0f}) matures in {days_left} days on {fd.maturity_date}."
                db.add(AlertLog(user_id=user_id, alert_type=AlertType.fd_maturity, message=message))
                await _send_email(
                    to=user.email,
                    subject=f"⚠️ FD Maturity Alert — {days_left} days left",
                    html=f"<p>{message}</p><p>Please plan your reinvestment.</p>",
                )

    # --- Credit Card Due Alert ---
    cc_config = (await db.execute(
        select(AlertConfig).where(
            AlertConfig.user_id == user_id,
            AlertConfig.alert_type == AlertType.credit_card_due,
            AlertConfig.enabled == True,
        )
    )).scalar_one_or_none()
    cc_days = cc_config.threshold_days if cc_config and cc_config.threshold_days else 5

    cards = (await db.execute(select(CreditCard).where(CreditCard.user_id == user_id))).scalars().all()
    for card in cards:
        if card.payment_due_date:
            days_to_due = (card.payment_due_date - today).days
            if 0 < days_to_due <= cc_days and card.outstanding_inr > 0:
                message = f"Credit card '{card.card_name}' payment of ₹{card.outstanding_inr:,.0f} is due in {days_to_due} days ({card.payment_due_date})."
                db.add(AlertLog(user_id=user_id, alert_type=AlertType.credit_card_due, message=message))
                await _send_email(
                    to=user.email,
                    subject=f"💳 Credit Card Due — {days_to_due} days",
                    html=f"<p>{message}</p>",
                )

    # --- Net Worth Milestone Alert ---
    milestone_config = (await db.execute(
        select(AlertConfig).where(
            AlertConfig.user_id == user_id,
            AlertConfig.alert_type == AlertType.net_worth_milestone,
            AlertConfig.enabled == True,
        )
    )).scalar_one_or_none()

    if milestone_config and milestone_config.threshold_value:
        target = milestone_config.threshold_value
        snapshots = (await db.execute(
            select(NetWorthSnapshot)
            .where(NetWorthSnapshot.user_id == user_id)
            .order_by(NetWorthSnapshot.snapshot_date.desc())
            .limit(2)
        )).scalars().all()

        if len(snapshots) >= 2:
            latest = snapshots[0]
            previous = snapshots[1]
            if previous.net_worth_inr < target <= latest.net_worth_inr:
                message = f"🎉 Your net worth has crossed ₹{target:,.0f}! Current net worth: ₹{latest.net_worth_inr:,.0f}."
                db.add(AlertLog(user_id=user_id, alert_type=AlertType.net_worth_milestone, message=message))
                await _send_email(
                    to=user.email,
                    subject="🎉 Net Worth Milestone Reached!",
                    html=f"<p>{message}</p>",
                )

    await db.flush()
