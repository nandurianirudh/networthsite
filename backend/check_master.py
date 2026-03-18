import asyncio
from sqlalchemy import select
from app.database import AsyncSessionLocal
from app.models import User

async def check():
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(User).where(User.is_master == True))
        users = result.scalars().all()
        if not users:
            print("No master users found")
        for u in users:
            print(f"MASTER: {u.email}")

if __name__ == '__main__':
    asyncio.run(check())
