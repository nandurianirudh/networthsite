# NetWorth Tracker

A full-stack application for tracking your net worth, supporting manual entries, CSV uploads, and live integrations via Alpha Vantage, CoinGecko, and Zerodha Kite.

## Tech Stack
- **Frontend**: Next.js 14, Tailwind CSS, Recharts, Axios
- **Backend**: FastAPI, SQLAlchemy (async), PostgreSQL, APScheduler
- **Database**: PostgreSQL (Dockerized for local development)

## Prerequisites
- Docker & Docker Compose
- Node.js & npm (v18+)
- Python (v3.12+)

---

## 🚀 Running the Project Locally

To run the application locally, you need to start the PostgreSQL database, the FastAPI backend, and the Next.js frontend.

### 1. Database (Docker)
Ensure Docker is running on your machine, then open a terminal in the root directory and start the PostgreSQL container:
```bash
docker start networth_db
```
*(If the container isn't created yet, run `docker-compose up -d postgres`).*

### 2. Backend (FastAPI)
Open a new terminal, navigate to the `backend` folder, activate your virtual environment, and run the FastAPI server:
```bash
cd backend

# On Windows:
.\venv\Scripts\activate

# Start Uvicorn:
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```
*(The backend runs on http://localhost:8000. You can view the API documentation at http://localhost:8000/docs).*

### 3. Frontend (Next.js)
Open a terminal, navigate to the `frontend` folder, and start the development server:
```bash
cd frontend
npm run dev
```
*(The frontend runs on http://localhost:3000).*

---

## 🧪 Demo Account

If you want to test the dashboard with realistic dummy data out of the box, run the database seeder script while the database is running:
```bash
cd backend
.\venv\Scripts\activate
python seed_demo.py
```
This will insert a demo user and sample assets/liabilities. You can then log into `http://localhost:3000` with:
- **Email:** `demo@example.com`
- **Password:** `demo123`