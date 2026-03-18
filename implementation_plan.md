# NetWorth Tracker — Implementation Plan & Status (Phase 1 MVP)

Building a personal net worth tracker as a full-stack web app — local first, then cloud-deployed. Multi-user-ready DB schema, single-user UI in Phase 1.

---

## 1. Current Progress Status (What is Done vs. Not Done)

### ✅ What is DONE
1. **Foundation & Config**:
   - `requirements.txt` (pinned), `.gitignore`, `.env.example`, `docker-compose.yml`.
   - `create_templates.py` written and executed to generate 9 blank Excel templates for data uploads.
   - Pydantic `config.py` loading all variables correctly.
2. **Database & ORM**:
   - Full async SQLAlchemy ORM models written (`models.py`) with all 18+ required tables and `user_id` multi-user readiness.
   - Database connection and session management (`database.py`) with `create_tables()` running on app startup.
3. **Core API Logic**:
   - Authentication (JWT + bcrypt), password verification, and `get_current_user` dependencies.
   - Core financial calculation services (FD compounded interest, loan amortisation schedule, overall net worth computation).
4. **Backend API Endpoints (FastAPI)**:
   - `auth.py`: register, login, profile endpoints.
   - `dashboard.py`: aggregated summaries, asset/liability totals, and historical chart data.
   - `assets.py`: CRUD for Crypto, FDs, PPF, EPF, Emergency Fund, Bank Balances, Coins, US Equities, Gold.
   - `liabilities.py`: Loans with amortisation calculation; Credit Cards with utilisation limits.
   - `uploads.py`: Upload endpoints for all 9 Excel templates with row-by-row parsing and database replacement logic.
   - `integrations.py`: Zerodha Kite OAuth flow, token encryption, and manual sync route.
   - `alerts.py`: Alerts config, acknowledge routes, and evaluation logic.
5. **Integrations & Jobs**:
   - External APIs written: `kite.py` (Zerodha), `coingecko.py` (Crypto), `frankfurter.py` (Forex), `gold.py` (Gold), `alpha_vantage.py` (US Equities).
   - APScheduler configured with cron jobs (9 AM Market, 3:50 PM Kite, midnight Net Worth snapshot).
6. **Frontend UI (Next.js)**:
   - Scaffolded with Tailwind + TypeScript.
   - API client wrapper (`axios` with JWT interceptors).
   - `AuthContext` for JWT state management.
   - Main Pages Written: `/login`, `/register`, `/dashboard`, `/assets/fds`, `/assets/crypto`, `/liabilities`, `/uploads`, `/integrations`.
   - Reusable `Sidebar` component.

### ⬜ What is NOT DONE
1. **Frontend Pages Missing**:
   - We still need to build the `/alerts` page to configure thresholds.
   - We still need to build the `/profile` page for account settings.
   - Some secondary asset pages (PPF, EPF, Gold, Bank, Equities) are purely managed via the Uploads excel templates right now — we haven't built dedicated CRUD screens for them besides the upload screen.
2. **Database Migrations (Alembic)**:
   - Alembic structure is omitted currently; we rely on `SQLAlchemy.create_all()` on server start for dev. Production deployment will require Alembic setups.
3. **Comprehensive Testing**:
   - No `pytest` suite has been written yet.
4. **Cloud Deployment**:
   - Render.com setup, managed PostgreSQL provisioning, and environment variable setup on the cloud have not been started.

---

## 2. Identified Potential Codebase Issues

Based on our implementation so far and recent test runs, here are the potential issues we are facing or will face:

1. **Backend Startup / Database Connection Failure**:
   - **Issue**: During our local verification run, FastAPI failed to start cleanly on port 8000. It threw an "Unable to connect to remote server" error.
   - **Reason**: The PostgreSQL Docker container might take a few seconds to fully initialize its networking, but FastAPI's `create_tables()` attempts to access it immediately inside the `lifespan` hook. Additionally, `asyncpg` combined with SQLAlchemy can be very strict about connection strings and driver dependencies (we just added `greenlet`, but there might be a password/user mismatch in Docker config vs `.env`).
2. **Missing UI Pages (404 Risks)**:
   - **Issue**: The `Sidebar.tsx` navigation component has active links to `/alerts` and `/profile`, but those routes do not exist yet in the Next.js `app/` directory. Clicking them will result in a 404 page.
3. **Template Upload Error Handling**:
   - **Issue**: The `uploads.py` router currently requires exact column names (e.g. `bank_name`, `principal_inr`) and expects perfect formatting. Given Excel dates can sometimes parse as timestamps or strings, `pd.to_datetime()` might throw errors on ambiguous formats (e.g., MM/DD/YYYY vs DD/MM/YYYY) causing the entire upload to fail.
4. **Blank Environment Variables**:
   - **Issue**: The local `.env` has blank API keys. The integrations (Alpha Vantage, GoldAPI) have failsafe skips, but CoinGecko might hit rate limits natively, and Zerodha OAuth will immediately crash if `KITE_API_KEY` is completely missing when the user clicks 'Connect'.
5. **No Email Delivery Strategy in Dev**:
   - **Issue**: The `alerts.py` service tries to use `resend.api_key`. If the key is left empty, the Resend SDK doesn't always fail gracefully; it might throw a ValueError and crash the APScheduler background job doing the daily alert check.
6. **Cross-Origin Configuration (CORS)**:
   - **Issue**: `main.py` uses `allow_origins=["http://localhost:3000"]`. If someone tests on their phone via `192.168.x.x:3000` locally, the backend will reject the browser requests.

---

## 3. Technology Stack Reference

| Layer | Choice |
|---|---|
| **Frontend** | **Next.js 14** (App Router), Tailwind CSS, Recharts |
| **Backend** | **FastAPI (Python)**, Pydantic, APScheduler |
| **Database & ORM** | **PostgreSQL**, SQLAlchemy 2.0 (asyncpg) |
| **Auth & Encryption** | **JWT (python-jose)** + bcrypt, `cryptography` (Fernet) |
| **File Parsing** | **openpyxl + pandas** (Server-side) |

## 4. Next Technical Steps (Once Restarted)
1. Add a retry/backoff wrapper to FastAPI's DB `create_tables()` so it waits for Docker Postgres to boot.
2. Build the missing `/alerts` and `/profile` Next.js pages.
3. Make the Resend SDK failing graceful in `alerts.py` if no key is present.
4. Add basic Python `pytest` tests to safely verify computations (like XIRR, FD interest, Amortisation) without relying on the UI.
