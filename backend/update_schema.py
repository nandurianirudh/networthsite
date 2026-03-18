import asyncio
from sqlalchemy import text
from app.database import engine

async def update_schema():
    async with engine.begin() as conn:
        print("Adding is_master column...")
        try:
            await conn.execute(text("ALTER TABLE users ADD COLUMN is_master BOOLEAN DEFAULT FALSE"))
            await conn.commit()
            print("Column added successfully")
        except Exception as e:
            print(f"Error adding column (maybe it already exists?): {e}")

if __name__ == '__main__':
    asyncio.run(update_schema())
