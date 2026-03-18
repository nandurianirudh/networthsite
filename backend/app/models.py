"""
SQLAlchemy ORM Models — all tables defined here.
Every financial data table includes user_id FK for multi-user readiness.
"""

from datetime import datetime, date
from decimal import Decimal
from sqlalchemy import (
    String, Text, DateTime, Date, Numeric, Integer, Boolean,
    ForeignKey, Enum as SAEnum, func
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base
import enum


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class CompoundingType(str, enum.Enum):
    simple = "simple"
    monthly = "monthly"
    quarterly = "quarterly"
    annually = "annually"


class LoanType(str, enum.Enum):
    home = "home"
    car = "car"
    student = "student"
    personal = "personal"
    other = "other"


class MetalType(str, enum.Enum):
    silver = "silver"
    gold = "gold"
    other = "other"


class AlertType(str, enum.Enum):
    fd_maturity = "fd_maturity"
    net_worth_milestone = "net_worth_milestone"
    stock_drop = "stock_drop"
    crypto_drop = "crypto_drop"
    credit_card_due = "credit_card_due"
    sync_failure = "sync_failure"
    weekly_digest = "weekly_digest"


class UploadCategory(str, enum.Enum):
    fd = "fd"
    ppf = "ppf"
    epf = "epf"
    emergency_fund = "emergency_fund"
    bank_balance = "bank_balance"
    coin_collection = "coin_collection"
    us_equities = "us_equities"
    loans = "loans"
    credit_cards = "credit_cards"


# ---------------------------------------------------------------------------
# Users
# ---------------------------------------------------------------------------

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str | None] = mapped_column(String(255), nullable=True)  # None for OAuth users
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    google_id: Mapped[str | None] = mapped_column(String(255), unique=True, nullable=True)
    kite_api_key: Mapped[str | None] = mapped_column(String(255), nullable=True)
    kite_api_secret: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_master: Mapped[bool] = mapped_column(Boolean, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    net_worth_snapshots: Mapped[list["NetWorthSnapshot"]] = relationship(back_populates="user")
    fixed_deposits: Mapped[list["FixedDeposit"]] = relationship(back_populates="user")
    ppf_balance: Mapped["PPFBalance | None"] = relationship(back_populates="user", uselist=False)
    epf_balance: Mapped["EPFBalance | None"] = relationship(back_populates="user", uselist=False)
    emergency_funds: Mapped[list["EmergencyFund"]] = relationship(back_populates="user")
    bank_accounts: Mapped[list["BankAccount"]] = relationship(back_populates="user")
    coin_holdings: Mapped[list["CoinHolding"]] = relationship(back_populates="user")
    crypto_holdings: Mapped[list["CryptoHolding"]] = relationship(back_populates="user")
    us_equity_holdings: Mapped[list["USEquityHolding"]] = relationship(back_populates="user")
    loans: Mapped[list["Loan"]] = relationship(back_populates="user")
    credit_cards: Mapped[list["CreditCard"]] = relationship(back_populates="user")
    kite_token: Mapped["KiteToken | None"] = relationship(back_populates="user", uselist=False)
    upload_history: Mapped[list["UploadHistory"]] = relationship(back_populates="user")
    alert_configs: Mapped[list["AlertConfig"]] = relationship(back_populates="user")
    alert_logs: Mapped[list["AlertLog"]] = relationship(back_populates="user")


# ---------------------------------------------------------------------------
# Net Worth Snapshot (daily history)
# ---------------------------------------------------------------------------

class NetWorthSnapshot(Base):
    __tablename__ = "net_worth_snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    snapshot_date: Mapped[date] = mapped_column(Date, nullable=False)
    total_assets_inr: Mapped[Decimal] = mapped_column(Numeric(20, 2), default=0)
    total_liabilities_inr: Mapped[Decimal] = mapped_column(Numeric(20, 2), default=0)
    net_worth_inr: Mapped[Decimal] = mapped_column(Numeric(20, 2), default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    user: Mapped["User"] = relationship(back_populates="net_worth_snapshots")


# ---------------------------------------------------------------------------
# Fixed Deposits
# ---------------------------------------------------------------------------

class FixedDeposit(Base):
    __tablename__ = "fixed_deposits"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    bank_name: Mapped[str] = mapped_column(String(255), nullable=False)
    principal_inr: Mapped[Decimal] = mapped_column(Numeric(20, 2), nullable=False)
    interest_rate: Mapped[Decimal] = mapped_column(Numeric(6, 3), nullable=False)  # e.g. 7.250
    compounding: Mapped[CompoundingType] = mapped_column(SAEnum(CompoundingType), default=CompoundingType.quarterly)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    maturity_date: Mapped[date] = mapped_column(Date, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    user: Mapped["User"] = relationship(back_populates="fixed_deposits")


# ---------------------------------------------------------------------------
# PPF
# ---------------------------------------------------------------------------

class PPFBalance(Base):
    __tablename__ = "ppf_balance"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    balance_inr: Mapped[Decimal] = mapped_column(Numeric(20, 2), nullable=False)
    source_institution: Mapped[str | None] = mapped_column(String(255), nullable=True)
    annual_rate: Mapped[Decimal] = mapped_column(Numeric(6, 3), default=Decimal("7.1"))
    last_updated: Mapped[date] = mapped_column(Date, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    user: Mapped["User"] = relationship(back_populates="ppf_balance")


# ---------------------------------------------------------------------------
# EPF
# ---------------------------------------------------------------------------

class EPFBalance(Base):
    __tablename__ = "epf_balance"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    balance_inr: Mapped[Decimal] = mapped_column(Numeric(20, 2), nullable=False)
    employee_contribution_ytd: Mapped[Decimal] = mapped_column(Numeric(20, 2), default=0)
    employer_contribution_ytd: Mapped[Decimal] = mapped_column(Numeric(20, 2), default=0)
    last_updated: Mapped[date] = mapped_column(Date, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    user: Mapped["User"] = relationship(back_populates="epf_balance")


# ---------------------------------------------------------------------------
# Emergency Fund
# ---------------------------------------------------------------------------

class EmergencyFund(Base):
    __tablename__ = "emergency_funds"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    institution_name: Mapped[str] = mapped_column(String(255), nullable=False)
    balance_inr: Mapped[Decimal] = mapped_column(Numeric(20, 2), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    user: Mapped["User"] = relationship(back_populates="emergency_funds")


# ---------------------------------------------------------------------------
# Bank Accounts
# ---------------------------------------------------------------------------

class BankAccount(Base):
    __tablename__ = "bank_accounts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    bank_name: Mapped[str] = mapped_column(String(255), nullable=False)
    account_type: Mapped[str] = mapped_column(String(100), nullable=False)  # savings, current
    balance_inr: Mapped[Decimal] = mapped_column(Numeric(20, 2), nullable=False)
    as_of_date: Mapped[date] = mapped_column(Date, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    user: Mapped["User"] = relationship(back_populates="bank_accounts")


# ---------------------------------------------------------------------------
# Coin Collection
# ---------------------------------------------------------------------------

class CoinHolding(Base):
    __tablename__ = "coin_holdings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    coin_name: Mapped[str] = mapped_column(String(255), nullable=False)
    mint_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    metal: Mapped[MetalType] = mapped_column(SAEnum(MetalType), default=MetalType.silver)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    estimated_value_per_coin_inr: Mapped[Decimal] = mapped_column(Numeric(20, 2), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    user: Mapped["User"] = relationship(back_populates="coin_holdings")


# ---------------------------------------------------------------------------
# Crypto Holdings
# ---------------------------------------------------------------------------

class CryptoHolding(Base):
    __tablename__ = "crypto_holdings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    coin_id: Mapped[str] = mapped_column(String(100), nullable=False)  # CoinGecko ID e.g. "bitcoin"
    ticker: Mapped[str] = mapped_column(String(20), nullable=False)    # e.g. "BTC"
    coin_name: Mapped[str] = mapped_column(String(255), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(30, 10), nullable=False)
    avg_buy_price_inr: Mapped[Decimal | None] = mapped_column(Numeric(20, 2), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    user: Mapped["User"] = relationship(back_populates="crypto_holdings")


class CryptoPrice(Base):
    """Shared price cache — refreshed daily by APScheduler."""
    __tablename__ = "crypto_prices"

    coin_id: Mapped[str] = mapped_column(String(100), primary_key=True)
    price_inr: Mapped[Decimal] = mapped_column(Numeric(20, 2), nullable=False)
    price_usd: Mapped[Decimal | None] = mapped_column(Numeric(20, 6), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


# ---------------------------------------------------------------------------
# US Equity Holdings
# ---------------------------------------------------------------------------

class USEquityHolding(Base):
    __tablename__ = "us_equity_holdings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    ticker: Mapped[str] = mapped_column(String(20), nullable=False)      # e.g. "AMZN"
    company_name: Mapped[str | None] = mapped_column(String(255), nullable=True)  # e.g. "Amazon.com Inc"
    quantity: Mapped[Decimal] = mapped_column(Numeric(20, 6), nullable=False)
    avg_buy_price_usd: Mapped[Decimal | None] = mapped_column(Numeric(20, 6), nullable=True)   # Unit Cost
    account_type: Mapped[str | None] = mapped_column(String(50), nullable=True)  # Cash, IRA, Roth IRA
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    user: Mapped["User"] = relationship(back_populates="us_equity_holdings")


class USEquityPrice(Base):
    """Shared EOD price cache."""
    __tablename__ = "us_equity_prices"

    ticker: Mapped[str] = mapped_column(String(20), primary_key=True)
    price_usd: Mapped[Decimal] = mapped_column(Numeric(20, 6), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class ForexRate(Base):
    """USD/INR rate refreshed daily."""
    __tablename__ = "forex_rates"

    currency_pair: Mapped[str] = mapped_column(String(10), primary_key=True)  # "USDINR"
    rate: Mapped[Decimal] = mapped_column(Numeric(12, 4), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class GoldPrice(Base):
    """Gold price per gram in INR, refreshed daily."""
    __tablename__ = "gold_prices"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    price_per_gram_inr: Mapped[Decimal] = mapped_column(Numeric(20, 2), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class GoldHolding(Base):
    """User's physical gold holdings in grams."""
    __tablename__ = "gold_holdings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    weight_grams: Mapped[Decimal] = mapped_column(Numeric(10, 3), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


# ---------------------------------------------------------------------------
# Loans
# ---------------------------------------------------------------------------

class Loan(Base):
    __tablename__ = "loans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    loan_type: Mapped[LoanType] = mapped_column(SAEnum(LoanType), nullable=False)
    lender: Mapped[str] = mapped_column(String(255), nullable=False)
    outstanding_principal_inr: Mapped[Decimal] = mapped_column(Numeric(20, 2), nullable=False)
    interest_rate: Mapped[Decimal] = mapped_column(Numeric(6, 3), nullable=False)
    emi_inr: Mapped[Decimal] = mapped_column(Numeric(20, 2), nullable=False)
    remaining_tenure_months: Mapped[int] = mapped_column(Integer, nullable=False)
    next_due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    user: Mapped["User"] = relationship(back_populates="loans")


# ---------------------------------------------------------------------------
# Credit Cards
# ---------------------------------------------------------------------------

class CreditCard(Base):
    __tablename__ = "credit_cards"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    card_name: Mapped[str] = mapped_column(String(255), nullable=False)
    issuer: Mapped[str] = mapped_column(String(255), nullable=False)
    outstanding_inr: Mapped[Decimal] = mapped_column(Numeric(20, 2), default=0)
    credit_limit_inr: Mapped[Decimal] = mapped_column(Numeric(20, 2), nullable=False)
    payment_due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    user: Mapped["User"] = relationship(back_populates="credit_cards")


# ---------------------------------------------------------------------------
# Kite Connect Token
# ---------------------------------------------------------------------------

class KiteToken(Base):
    __tablename__ = "kite_tokens"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    encrypted_access_token: Mapped[str] = mapped_column(Text, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    last_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    user: Mapped["User"] = relationship(back_populates="kite_token")


# Zerodha equity/MF holdings (synced via Kite)
class KiteEquityHolding(Base):
    __tablename__ = "kite_equity_holdings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    tradingsymbol: Mapped[str] = mapped_column(String(50), nullable=False)
    exchange: Mapped[str] = mapped_column(String(10), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    average_price: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)
    last_price: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)
    pnl: Mapped[Decimal] = mapped_column(Numeric(20, 2), nullable=False)
    synced_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class KiteMFHolding(Base):
    __tablename__ = "kite_mf_holdings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    tradingsymbol: Mapped[str] = mapped_column(String(100), nullable=False)
    fund_name: Mapped[str] = mapped_column(String(500), nullable=False)
    units: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)
    average_price: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)
    last_price: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)
    pnl: Mapped[Decimal] = mapped_column(Numeric(20, 2), nullable=False)
    synced_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


# ---------------------------------------------------------------------------
# Upload History
# ---------------------------------------------------------------------------

class UploadHistory(Base):
    __tablename__ = "upload_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    category: Mapped[UploadCategory] = mapped_column(SAEnum(UploadCategory), nullable=False)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    row_count: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(50), default="success")  # success / error
    error_details: Mapped[str | None] = mapped_column(Text, nullable=True)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    user: Mapped["User"] = relationship(back_populates="upload_history")


# ---------------------------------------------------------------------------
# Alerts
# ---------------------------------------------------------------------------

class AlertConfig(Base):
    __tablename__ = "alert_configs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    alert_type: Mapped[AlertType] = mapped_column(SAEnum(AlertType), nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    threshold_value: Mapped[Decimal | None] = mapped_column(Numeric(20, 2), nullable=True)  # % or INR depending on type
    threshold_days: Mapped[int | None] = mapped_column(Integer, nullable=True)  # days before event
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    user: Mapped["User"] = relationship(back_populates="alert_configs")


class AlertLog(Base):
    __tablename__ = "alert_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    alert_type: Mapped[AlertType] = mapped_column(SAEnum(AlertType), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    acknowledged: Mapped[bool] = mapped_column(Boolean, default=False)
    triggered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    user: Mapped["User"] = relationship(back_populates="alert_logs")


# ---------------------------------------------------------------------------
# Manual refresh rate-limit tracker
# ---------------------------------------------------------------------------

class RefreshTracker(Base):
    __tablename__ = "refresh_tracker"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    refresh_date: Mapped[date] = mapped_column(Date, nullable=False)
    count: Mapped[int] = mapped_column(Integer, default=0)
