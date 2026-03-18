import asyncio
from sqlalchemy import select
from app.database import AsyncSessionLocal
from app.models import User

async def check():
    try:
        async with AsyncSessionLocal() as session:
            print("Connecting to DB...")
            result = await session.execute(select(User))
            users = result.scalars().all()
            print(f"Total users found: {len(users)}")
            for u in users:
                print(f"User: {u.email} | Master: {u.is_master}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == '__main__':
    asyncio.run(check())
