from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # Database
    database_url: str = "postgresql+asyncpg://networthuser:networthpass@localhost:5432/networthdb"

    # Auth
    jwt_secret: str = "dev_secret_change_in_production"
    jwt_algorithm: str = "HS256"
    jwt_expire_days: int = 30

    # Encryption (for Kite tokens)
    encryption_key: str = ""

    # Zerodha Kite Connect
    kite_api_key: str = ""
    kite_api_secret: str = ""
    kite_redirect_url: str = "http://localhost:3000/integrations/zerodha/callback"

    # Alpha Vantage
    alpha_vantage_key: str = ""

    # Gold API
    gold_api_key: str = ""

    # CoinGecko
    coingecko_api_key: str = ""

    # Resend email
    resend_api_key: str = ""
    resend_from_email: str = "alerts@example.com"

    # App
    app_env: str = "development"
    frontend_url: str = "http://localhost:3000"
    backend_url: str = "http://localhost:8000"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
