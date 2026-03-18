import asyncio
from sqlalchemy import select
from app.database import AsyncSessionLocal
from app.models import User

async def promote():
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(User).order_by(User.created_at.asc()).limit(1))
        user = result.scalar_one_or_none()
        if user:
            print(f"Promoting user: {user.email}")
            user.is_master = True
            await session.commit()
            print("Promotion successful")
        else:
            print("No users found")

if __name__ == '__main__':
    asyncio.run(promote())
