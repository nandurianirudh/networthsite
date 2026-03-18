import asyncio
from sqlalchemy import text
from app.database import engine

async def update_schema():
    async with engine.begin() as conn:
        print("Adding company_name and account_type columns to us_equity_holdings...")
        try:
            await conn.execute(text("ALTER TABLE us_equity_holdings ADD COLUMN company_name VARCHAR(255)"))
            print("Column company_name added successfully")
        except Exception as e:
            print(f"Error adding company_name (maybe it already exists?): {e}")
            
        try:
            await conn.execute(text("ALTER TABLE us_equity_holdings ADD COLUMN account_type VARCHAR(50)"))
            print("Column account_type added successfully")
        except Exception as e:
            print(f"Error adding account_type (maybe it already exists?): {e}")

if __name__ == '__main__':
    asyncio.run(update_schema())
