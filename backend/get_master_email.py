import asyncio
from sqlalchemy import select
from app.database import AsyncSessionLocal
from app.models import User

async def get_master():
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(User).where(User.is_master == True))
        user = result.scalars().first()
        if user:
            print(user.email)

if __name__ == '__main__':
    asyncio.run(get_master())
