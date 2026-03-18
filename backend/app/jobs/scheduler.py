"""
APScheduler daily sync jobs.
Schedules: 
  - 9:00 AM IST: crypto, gold, forex  
  - 3:50 PM IST: Kite equities (post-market)
  - 11:05 PM IST: MF NAV sync (post-AMFI)
  - 2:05 AM IST: US equities (post-NYSE close)
  - Daily midnight: net worth snapshots for all users
"""

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from sqlalchemy import select
import logging

logger = logging.getLogger(__name__)


def create_scheduler() -> AsyncIOScheduler:
    scheduler = AsyncIOScheduler(timezone="Asia/Kolkata")

    # Daily 9:00 AM IST: crypto, gold, forex
    scheduler.add_job(
        _sync_market_data,
        CronTrigger(hour=9, minute=0, timezone="Asia/Kolkata"),
        id="market_data_sync",
        replace_existing=True,
    )

    # Daily 3:50 PM IST: Zerodha equity sync (post-market close at 3:30 PM)
    scheduler.add_job(
        _sync_kite_all_users,
        CronTrigger(hour=15, minute=50, timezone="Asia/Kolkata"),
        id="kite_sync",
        replace_existing=True,
    )

    # Daily 2:05 AM IST: US equities (NYSE closes at ~1:30 AM IST)
    scheduler.add_job(
        _sync_us_equities,
        CronTrigger(hour=2, minute=5, timezone="Asia/Kolkata"),
        id="us_equity_sync",
        replace_existing=True,
    )

    # Daily 0:00 AM IST: write net worth snapshot for all active users
    scheduler.add_job(
        _write_snapshots_all_users,
        CronTrigger(hour=0, minute=0, timezone="Asia/Kolkata"),
        id="snapshot_writer",
        replace_existing=True,
    )

    # Daily 10:00 AM IST: check and send alerts
    scheduler.add_job(
        _send_alerts_all_users,
        CronTrigger(hour=10, minute=0, timezone="Asia/Kolkata"),
        id="alert_checker",
        replace_existing=True,
    )

    return scheduler


async def _sync_market_data():
    from app.database import AsyncSessionLocal
    from app.integrations.coingecko import refresh_crypto_prices
    from app.integrations.frankfurter import refresh_forex_rate
    from app.integrations.gold import refresh_gold_price

    async with AsyncSessionLocal() as db:
        try:
            result = await refresh_forex_rate(db)
            logger.info(f"Forex sync: {result}")
            result = await refresh_gold_price(db)
            logger.info(f"Gold sync: {result}")
            result = await refresh_crypto_prices(db)
            logger.info(f"Crypto sync: {result}")
            await db.commit()
        except Exception as e:
            logger.error(f"Market data sync failed: {e}")
            await db.rollback()


async def _sync_kite_all_users():
    from app.database import AsyncSessionLocal
    from app.models import User, KiteToken
    from app.integrations.kite import sync_kite_holdings

    async with AsyncSessionLocal() as db:
        try:
            users = (await db.execute(select(User).where(User.is_active == True))).scalars().all()
            for user in users:
                token = (await db.execute(select(KiteToken).where(KiteToken.user_id == user.id))).scalar_one_or_none()
                if token:
                    result = await sync_kite_holdings(user.id, db)
                    logger.info(f"Kite sync user {user.id}: {result}")
            await db.commit()
        except Exception as e:
            logger.error(f"Kite sync failed: {e}")
            await db.rollback()


async def _sync_us_equities():
    from app.database import AsyncSessionLocal
    from app.integrations.alpha_vantage import refresh_us_equity_prices

    async with AsyncSessionLocal() as db:
        try:
            result = await refresh_us_equity_prices(db)
            logger.info(f"US equity sync: {result}")
            await db.commit()
        except Exception as e:
            logger.error(f"US equity sync failed: {e}")
            await db.rollback()


async def _write_snapshots_all_users():
    from app.database import AsyncSessionLocal
    from app.models import User
    from app.services import compute_and_save_snapshot

    async with AsyncSessionLocal() as db:
        try:
            users = (await db.execute(select(User).where(User.is_active == True))).scalars().all()
            for user in users:
                await compute_and_save_snapshot(user.id, db)
                logger.info(f"Snapshot written for user {user.id}")
            await db.commit()
        except Exception as e:
            logger.error(f"Snapshot write failed: {e}")
            await db.rollback()


async def _send_alerts_all_users():
    from app.database import AsyncSessionLocal
    from app.models import User
    from app.routers.alerts import check_and_send_alerts

    async with AsyncSessionLocal() as db:
        try:
            users = (await db.execute(select(User).where(User.is_active == True))).scalars().all()
            for user in users:
                await check_and_send_alerts(user.id, db)
            await db.commit()
        except Exception as e:
            logger.error(f"Alert check failed: {e}")
            await db.rollback()
