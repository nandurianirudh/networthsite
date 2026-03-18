"""
FastAPI application entry point.
"""

from contextlib import asynccontextmanager
import asyncio
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import OperationalError
from app.config import get_settings
from app.database import create_tables
from app.jobs.scheduler import create_scheduler
from app.routers import auth, dashboard, assets, liabilities, uploads, integrations, alerts, admin

logger = logging.getLogger(__name__)
settings = get_settings()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Retry DB connection for up to 30 seconds
    retries = 15
    for i in range(retries):
        try:
            await create_tables()
            logger.info("Database tables created/verified successfully.")
            break
        except (OperationalError, ConnectionRefusedError) as e:
            if i == retries - 1:
                logger.error("Failed to connect to the database after multiple retries.")
                raise e
            logger.warning(f"Database not ready yet, retrying in 2 seconds... ({i+1}/{retries})")
            await asyncio.sleep(2)
            
    scheduler = create_scheduler()
    scheduler.start()
    yield
    # Shutdown
    scheduler.shutdown()

app = FastAPI(
    title="NetWorth Tracker API",
    description="Personal net worth tracking — assets, liabilities, integrations.",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS — allow Next.js dev server and production frontend, including local network IPs
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        settings.frontend_url, 
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_origin_regex=r"http://192\.168\.\d+\.\d+:3000", # Allow local network
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Content-Disposition"],
)

# Routers
app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(assets.router)
app.include_router(liabilities.router)
app.include_router(uploads.router)
app.include_router(integrations.router)
app.include_router(alerts.router)
app.include_router(admin.router)


@app.get("/health")
async def health():
    return {"status": "ok", "env": settings.app_env}
