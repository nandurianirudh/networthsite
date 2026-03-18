import asyncio
import os
from datetime import datetime, timedelta
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import AsyncSessionLocal
from app.models import User, FixedDeposit, CryptoHolding, Loan, CreditCard
from app.auth import hash_password

async def seed_demo():
    async with AsyncSessionLocal() as db:
        # 1. Create Demo User
        demo_email = "demo@example.com"
        result = await db.execute(text("SELECT id FROM users WHERE email = :email"), {"email": demo_email})
        existing = result.scalar_one_or_none()
        
        if existing:
            print("Demo user already exists. Login with demo@example.com / demo123")
            return

        hashed_pw = hash_password("demo123")
        demo_user = User(
            email=demo_email,
            hashed_password=hashed_pw,
            name="Demo User"
        )
        db.add(demo_user)
        await db.flush() # get ID

        user_id = demo_user.id

        # 2. Add some Fixed Deposits
        db.add_all([
            FixedDeposit(
                user_id=user_id,
                bank_name="HDFC Bank",
                principal_inr=500000,
                interest_rate=7.1,
                compounding="quarterly",
                start_date=(datetime.now() - timedelta(days=100)).date(),
                maturity_date=(datetime.now() + timedelta(days=265)).date()
            ),
            FixedDeposit(
                user_id=user_id,
                bank_name="SBI",
                principal_inr=1000000,
                interest_rate=6.5,
                compounding="annually",
                start_date=(datetime.now() - timedelta(days=500)).date(),
                maturity_date=(datetime.now() + timedelta(days=150)).date() # Mature soon
            )
        ])

        # 3. Add Crypto
        db.add_all([
            CryptoHolding(
                user_id=user_id,
                ticker="BTC",
                coin_name="Bitcoin",
                coin_id="bitcoin",
                quantity=0.15,
                avg_buy_price_inr=2500000
            ),
            CryptoHolding(
                user_id=user_id,
                ticker="ETH",
                coin_name="Ethereum",
                coin_id="ethereum",
                quantity=4.5,
                avg_buy_price_inr=150000
            )
        ])

        # 4. Add Liabilities
        db.add_all([
            Loan(
                user_id=user_id,
                loan_type="home",
                lender="HDFC Home Loans",
                outstanding_principal_inr=4500000,
                interest_rate=8.5,
                emi_inr=42000,
                remaining_tenure_months=180,
                next_due_date=(datetime.now() + timedelta(days=10)).date()
            ),
            CreditCard(
                user_id=user_id,
                card_name="Regalia Gold",
                issuer="HDFC",
                outstanding_inr=45000,
                credit_limit_inr=500000,
                payment_due_date=(datetime.now() + timedelta(days=15)).date()
            )
        ])

        await db.commit()
        print("Successfully seeded demo account! Email: demo@example.com | Password: demo123")


if __name__ == "__main__":
    asyncio.run(seed_demo())
