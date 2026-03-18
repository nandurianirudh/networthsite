import asyncio
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy import text
from app.config import get_settings

async def alter_db():
    engine = create_async_engine(get_settings().database_url)
    async with engine.begin() as conn:
        try:
            await conn.execute(text("ALTER TABLE users ADD COLUMN kite_api_key VARCHAR(255);"))
            print('Added kite_api_key')
        except Exception as e: print(e)
        try:
            await conn.execute(text("ALTER TABLE users ADD COLUMN kite_api_secret VARCHAR(255);"))
            print('Added kite_api_secret')
        except Exception as e: print(e)
        try:
            await conn.execute(text("ALTER TABLE ppf_balance ADD COLUMN source_institution VARCHAR(255);"))
            print('Added source_institution')
        except Exception as e: print(e)
            
asyncio.run(alter_db())
