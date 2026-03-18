"""Pydantic schemas for request/response validation."""

from datetime import datetime, date
from decimal import Decimal
from typing import Optional
from pydantic import BaseModel, EmailStr, field_validator
from app.models import CompoundingType, LoanType, MetalType, AlertType, UploadCategory


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------

class UserRegister(BaseModel):
    name: str
    email: EmailStr
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

class UserOut(BaseModel):
    id: int
    name: str
    email: str
    kite_api_key: str | None = None
    is_master: bool = False
    created_at: datetime
    model_config = {"from_attributes": True}

class UserSettingsUpdate(BaseModel):
    kite_api_key: Optional[str] = None
    kite_api_secret: Optional[str] = None


# ---------------------------------------------------------------------------
# Fixed Deposits
# ---------------------------------------------------------------------------

class FDCreate(BaseModel):
    bank_name: str
    principal_inr: Decimal
    interest_rate: Decimal
    compounding: CompoundingType = CompoundingType.quarterly
    start_date: date
    maturity_date: date
    notes: Optional[str] = None

class FDOut(FDCreate):
    id: int
    current_value_inr: Decimal  # computed
    days_to_maturity: int
    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Crypto
# ---------------------------------------------------------------------------

class CryptoHoldingCreate(BaseModel):
    coin_id: str  # CoinGecko ID
    ticker: str
    coin_name: str
    quantity: Decimal
    avg_buy_price_inr: Optional[Decimal] = None

class CryptoHoldingOut(CryptoHoldingCreate):
    id: int
    current_price_inr: Optional[Decimal] = None
    current_value_inr: Optional[Decimal] = None
    pnl_inr: Optional[Decimal] = None
    pnl_pct: Optional[Decimal] = None
    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# US Equities
# ---------------------------------------------------------------------------

class USEquityHoldingCreate(BaseModel):
    ticker: str                                    # Symbol e.g. "AMZN"
    company_name: Optional[str] = None             # Description e.g. "Amazon.com Inc"
    quantity: Decimal                              # Fractional shares supported
    avg_buy_price_usd: Optional[Decimal] = None    # Unit Cost
    account_type: Optional[str] = None             # Cash, IRA, Roth IRA, etc.
    notes: Optional[str] = None

class USEquityHoldingOut(USEquityHoldingCreate):
    id: int
    current_price_usd: Optional[Decimal] = None
    current_value_inr: Optional[Decimal] = None
    pnl_inr: Optional[Decimal] = None
    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Gold
# ---------------------------------------------------------------------------

class GoldHoldingUpdate(BaseModel):
    weight_grams: Decimal
    notes: Optional[str] = None

class GoldOut(BaseModel):
    weight_grams: Decimal
    price_per_gram_inr: Optional[Decimal] = None
    current_value_inr: Optional[Decimal] = None
    last_updated: Optional[datetime] = None
    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# PPF / EPF / Emergency Fund / Bank
# ---------------------------------------------------------------------------

class PPFUpdate(BaseModel):
    balance_inr: Decimal
    source_institution: Optional[str] = None
    annual_rate: Decimal = Decimal("7.1")
    last_updated: date

class EPFUpdate(BaseModel):
    balance_inr: Decimal
    employee_contribution_ytd: Decimal = Decimal("0")
    employer_contribution_ytd: Decimal = Decimal("0")
    last_updated: date

class EmergencyFundCreate(BaseModel):
    institution_name: str
    balance_inr: Decimal
    notes: Optional[str] = None

class EmergencyFundOut(EmergencyFundCreate):
    id: int
    model_config = {"from_attributes": True}

class BankAccountCreate(BaseModel):
    bank_name: str
    account_type: str
    balance_inr: Decimal
    as_of_date: date

class BankAccountOut(BankAccountCreate):
    id: int
    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Coin Collection
# ---------------------------------------------------------------------------

class CoinHoldingCreate(BaseModel):
    coin_name: str
    mint_year: Optional[int] = None
    metal: MetalType = MetalType.silver
    quantity: int
    estimated_value_per_coin_inr: Decimal
    notes: Optional[str] = None

class CoinHoldingOut(CoinHoldingCreate):
    id: int
    total_value_inr: Decimal
    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Loans & Credit Cards
# ---------------------------------------------------------------------------

class LoanCreate(BaseModel):
    loan_type: LoanType
    lender: str
    outstanding_principal_inr: Decimal
    interest_rate: Decimal
    emi_inr: Decimal
    remaining_tenure_months: int
    next_due_date: Optional[date] = None
    notes: Optional[str] = None

class LoanOut(LoanCreate):
    id: int
    total_interest_remaining: Decimal  # computed
    model_config = {"from_attributes": True}

class AmortisationRow(BaseModel):
    month: int
    opening_balance: Decimal
    emi: Decimal
    principal: Decimal
    interest: Decimal
    closing_balance: Decimal

class CreditCardCreate(BaseModel):
    card_name: str
    issuer: str
    outstanding_inr: Decimal = Decimal("0")
    credit_limit_inr: Decimal
    payment_due_date: Optional[date] = None

class CreditCardOut(CreditCardCreate):
    id: int
    days_to_due: Optional[int] = None
    utilisation_pct: Optional[Decimal] = None
    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------

class CategorySummary(BaseModel):
    category: str
    label: str
    value_inr: Decimal
    last_synced: Optional[datetime] = None

class DashboardSummary(BaseModel):
    total_assets_inr: Decimal
    total_liabilities_inr: Decimal
    net_worth_inr: Decimal
    assets: list[CategorySummary]
    liabilities: list[CategorySummary]
    kite_token_expired: bool = False
    refresh_count_today: int = 0


class NetWorthPoint(BaseModel):
    snapshot_date: date
    net_worth_inr: Decimal
    total_assets_inr: Decimal
    total_liabilities_inr: Decimal


# ---------------------------------------------------------------------------
# Alerts
# ---------------------------------------------------------------------------

class AlertConfigUpdate(BaseModel):
    alert_type: AlertType
    enabled: bool = True
    threshold_value: Optional[Decimal] = None
    threshold_days: Optional[int] = None

class AlertLogOut(BaseModel):
    id: int
    alert_type: AlertType
    message: str
    acknowledged: bool
    triggered_at: datetime
    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Upload
# ---------------------------------------------------------------------------

class UploadHistoryOut(BaseModel):
    id: int
    category: UploadCategory
    filename: str
    row_count: int
    status: str
    error_details: Optional[str] = None
    uploaded_at: datetime
    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Integrations
# ---------------------------------------------------------------------------

class IntegrationStatus(BaseModel):
    name: str
    connected: bool
    token_expired: bool = False
    last_synced_at: Optional[datetime] = None
    auth_url: Optional[str] = None
