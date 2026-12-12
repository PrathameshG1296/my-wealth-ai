"""Database models for MY WEALTH AI."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def new_uuid() -> str:
    return str(uuid.uuid4())


class OwnerAccount(Base):
    """Single authorized owner account. Strictly one record allowed."""

    __tablename__ = "owner_accounts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    pin_hash: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    preferred_language: Mapped[str] = mapped_column(String(5), default="hi", nullable=False)
    inactivity_lock_minutes: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    lock_on_background: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    biometric_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    onboarding_completed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    failed_login_attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    failed_pin_attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    locked_until: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    sessions: Mapped[list["DeviceSession"]] = relationship(back_populates="owner", cascade="all, delete-orphan")
    recovery_codes: Mapped[list["RecoveryCode"]] = relationship(back_populates="owner", cascade="all, delete-orphan")
    webauthn_credentials: Mapped[list["WebAuthnCredential"]] = relationship(back_populates="owner", cascade="all, delete-orphan")


class DeviceSession(Base):
    """Tracked authenticated device sessions."""

    __tablename__ = "device_sessions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    owner_id: Mapped[str] = mapped_column(ForeignKey("owner_accounts.id", ondelete="CASCADE"), nullable=False)
    token_jti: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    device_name: Mapped[str] = mapped_column(String(180), default="Unknown Browser")
    user_agent: Mapped[str] = mapped_column(String(500), default="")
    ip_address: Mapped[str] = mapped_column(String(64), default="")
    is_pin_unlocked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_revoked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    last_active_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    owner: Mapped["OwnerAccount"] = relationship(back_populates="sessions")


class WebAuthnCredential(Base):
    """Registered WebAuthn passkeys / fingerprint / Face ID credentials."""

    __tablename__ = "webauthn_credentials"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    owner_id: Mapped[str] = mapped_column(ForeignKey("owner_accounts.id", ondelete="CASCADE"), nullable=False)
    credential_id: Mapped[str] = mapped_column(String(512), unique=True, nullable=False)
    public_key_b64: Mapped[str] = mapped_column(Text, nullable=False)
    sign_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    device_label: Mapped[str] = mapped_column(String(120), default="Biometric Device")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    owner: Mapped["OwnerAccount"] = relationship(back_populates="webauthn_credentials")


class RecoveryCode(Base):
    """One-time cryptographic recovery codes for password reset."""

    __tablename__ = "recovery_codes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    owner_id: Mapped[str] = mapped_column(ForeignKey("owner_accounts.id", ondelete="CASCADE"), nullable=False)
    code_hash: Mapped[str] = mapped_column(Text, nullable=False)
    used: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    used_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    owner: Mapped["OwnerAccount"] = relationship(back_populates="recovery_codes")


class SecurityLog(Base):
    """Immutable audit log of security-sensitive events."""

    __tablename__ = "security_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    severity: Mapped[str] = mapped_column(String(20), default="INFO", nullable=False)
    detail: Mapped[str] = mapped_column(Text, nullable=False)
    ip_address: Mapped[str] = mapped_column(String(64), default="")
    device_name: Mapped[str] = mapped_column(String(180), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class FinancialProfile(Base):
    """Owner's personal financial profile (all fields optional initially, sensitive notes encrypted)."""

    __tablename__ = "financial_profiles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    owner_id: Mapped[str] = mapped_column(ForeignKey("owner_accounts.id", ondelete="CASCADE"), unique=True, nullable=False)

    monthly_income_inr: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    monthly_expenses_inr: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    total_savings_inr: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    loans_emi_monthly_inr: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    total_debt_outstanding_inr: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    emergency_fund_inr: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    existing_investments_inr: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    monthly_investment_capacity_inr: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    investment_horizon_years: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    risk_tolerance: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)  # conservative | moderate | balanced | growth
    primary_goals_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    encrypted_private_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class PortfolioHolding(Base):
    """Actual recorded asset holdings across stocks, mutual funds, gold, silver, FD, bonds, cash."""

    __tablename__ = "portfolio_holdings"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    owner_id: Mapped[str] = mapped_column(ForeignKey("owner_accounts.id", ondelete="CASCADE"), nullable=False)
    asset_category: Mapped[str] = mapped_column(String(32), nullable=False)  # stock | mutual_fund | gold | silver | fd | bond | cash | other
    symbol_or_code: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    quantity: Mapped[float] = mapped_column(Float, nullable=False)
    avg_buy_price_inr: Mapped[float] = mapped_column(Float, nullable=False)
    current_price_inr: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    purchase_date: Mapped[Optional[str]] = mapped_column(String(16), nullable=True)
    sector_or_scheme_type: Mapped[str] = mapped_column(String(80), default="General")
    notes_encrypted: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class SipPlan(Base):
    """Tracked Systematic Investment Plans."""

    __tablename__ = "sip_plans"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    owner_id: Mapped[str] = mapped_column(ForeignKey("owner_accounts.id", ondelete="CASCADE"), nullable=False)
    fund_name: Mapped[str] = mapped_column(String(180), nullable=False)
    scheme_code: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    monthly_amount_inr: Mapped[float] = mapped_column(Float, nullable=False)
    step_up_pct_yearly: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    expected_annual_return_pct: Mapped[float] = mapped_column(Float, default=12.0, nullable=False)
    duration_years: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    sip_day_of_month: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class FinancialGoal(Base):
    """Owner's named financial goals in INR."""

    __tablename__ = "financial_goals"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    owner_id: Mapped[str] = mapped_column(ForeignKey("owner_accounts.id", ondelete="CASCADE"), nullable=False)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    target_amount_inr: Mapped[float] = mapped_column(Float, nullable=False)
    current_saved_inr: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    target_years: Mapped[int] = mapped_column(Integer, nullable=False)
    expected_return_pct: Mapped[float] = mapped_column(Float, default=10.0, nullable=False)
    inflation_pct: Mapped[float] = mapped_column(Float, default=6.0, nullable=False)
    priority: Mapped[str] = mapped_column(String(20), default="HIGH", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class PaperTradeOrder(Base):
    """Virtual paper-trading practice orders (zero real money)."""

    __tablename__ = "paper_trade_orders"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    owner_id: Mapped[str] = mapped_column(ForeignKey("owner_accounts.id", ondelete="CASCADE"), nullable=False)
    symbol: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    side: Mapped[str] = mapped_column(String(8), nullable=False)  # BUY | SELL
    quantity: Mapped[float] = mapped_column(Float, nullable=False)
    price_inr: Mapped[float] = mapped_column(Float, nullable=False)
    total_inr: Mapped[float] = mapped_column(Float, nullable=False)
    price_source: Mapped[str] = mapped_column(String(64), default="DEMO_EDUCATIONAL")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class NotificationItem(Base):
    """System alerts, freshness warnings, security notices, and goal milestones."""

    __tablename__ = "notifications"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    owner_id: Mapped[str] = mapped_column(ForeignKey("owner_accounts.id", ondelete="CASCADE"), nullable=False)
    category: Mapped[str] = mapped_column(String(32), nullable=False)  # SECURITY | RISK | DATA | GOAL | EDUCATION
    severity: Mapped[str] = mapped_column(String(16), default="INFO", nullable=False)
    title_en: Mapped[str] = mapped_column(String(200), nullable=False)
    title_hi: Mapped[str] = mapped_column(String(200), nullable=False)
    title_mr: Mapped[str] = mapped_column(String(200), nullable=False)
    message_en: Mapped[str] = mapped_column(Text, nullable=False)
    message_hi: Mapped[str] = mapped_column(Text, nullable=False)
    message_mr: Mapped[str] = mapped_column(Text, nullable=False)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ListedCompanyRecord(Base):
    """Master directory of NSE/BSE listed companies from official exchange CSV/feeds."""

    __tablename__ = "listed_companies"

    symbol: Mapped[str] = mapped_column(String(32), primary_key=True)  # e.g., TCS.NS
    base_symbol: Mapped[str] = mapped_column(String(24), index=True, nullable=False)  # e.g., TCS
    company_name: Mapped[str] = mapped_column(String(220), index=True, nullable=False)
    exchange: Mapped[str] = mapped_column(String(12), default="NSE", nullable=False)
    series: Mapped[str] = mapped_column(String(12), default="EQ", nullable=False)
    isin: Mapped[Optional[str]] = mapped_column(String(24), index=True, nullable=True)
    listing_date: Mapped[Optional[str]] = mapped_column(String(24), nullable=True)
    face_value: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    sector: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    industry: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    source_url: Mapped[str] = mapped_column(String(300), nullable=False)
    retrieved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class CompanyFinancialSnapshot(Base):
    """Persisted verified fundamental, valuation, governance, and classification snapshot."""

    __tablename__ = "company_financial_snapshots"

    symbol: Mapped[str] = mapped_column(String(32), primary_key=True)
    company_name: Mapped[str] = mapped_column(String(220), nullable=False)
    exchange: Mapped[str] = mapped_column(String(12), default="NSE", nullable=False)
    sector: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    industry: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)

    current_price_inr: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    pe_ratio: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    pb_ratio: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    eps: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    roe_pct: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    roce_pct: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    debt_to_equity: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    operating_margin_pct: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    revenue_growth_pct: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    net_profit_growth_pct: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    free_cashflow_inr: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    promoter_holding_pct: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    classification: Mapped[str] = mapped_column(String(80), nullable=False)
    quality_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    valuation_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    risk_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    payload_json: Mapped[str] = mapped_column(Text, nullable=False)
    source_url: Mapped[str] = mapped_column(String(300), nullable=False)
    data_date: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    verification_status: Mapped[str] = mapped_column(String(40), nullable=False)
    retrieved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class MutualFundResearchRecord(Base):
    """Persisted AMFI + MFapi.in verified mutual fund analysis and risk metrics."""

    __tablename__ = "mutual_fund_research"

    scheme_code: Mapped[str] = mapped_column(String(24), primary_key=True)
    scheme_name: Mapped[str] = mapped_column(String(260), index=True, nullable=False)
    amc: Mapped[Optional[str]] = mapped_column(String(160), nullable=True)
    plan_type: Mapped[str] = mapped_column(String(24), default="UNKNOWN", nullable=False)  # Direct | Regular | UNKNOWN
    option_type: Mapped[str] = mapped_column(String(24), default="UNKNOWN", nullable=False)  # Growth | IDCW | UNKNOWN
    category: Mapped[Optional[str]] = mapped_column(String(140), nullable=True)
    nav_inr: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    nav_date: Mapped[Optional[str]] = mapped_column(String(24), nullable=True)

    cagr_1y_pct: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    cagr_3y_pct: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    cagr_5y_pct: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    cagr_10y_pct: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    std_dev_pct: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    sharpe_ratio: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    max_drawdown_pct: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    payload_json: Mapped[str] = mapped_column(Text, nullable=False)
    source_url: Mapped[str] = mapped_column(String(300), nullable=False)
    verification_status: Mapped[str] = mapped_column(String(40), nullable=False)
    retrieved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class OpportunityScanResult(Base):
    """Latest verified opportunity scanner output."""

    __tablename__ = "opportunity_scans"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    scan_type: Mapped[str] = mapped_column(String(40), nullable=False)  # COMPANY_AND_FUND_SCREEN
    summary_json: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class MutualFundPortfolioHolding(Base):
    """Verified underlying company holdings imported from official AMC monthly portfolio disclosures."""

    __tablename__ = "mf_portfolio_holdings"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    scheme_code: Mapped[str] = mapped_column(String(24), index=True, nullable=False)
    company_name: Mapped[str] = mapped_column(String(220), nullable=False)
    symbol: Mapped[Optional[str]] = mapped_column(String(32), index=True, nullable=True)
    isin: Mapped[Optional[str]] = mapped_column(String(24), nullable=True)
    market_cap_bucket: Mapped[str] = mapped_column(String(24), default="Large Cap", nullable=False)  # Large Cap | Mid Cap | Small Cap | Debt | Cash | Other
    sector: Mapped[str] = mapped_column(String(120), default="General", nullable=False)
    allocation_pct: Mapped[float] = mapped_column(Float, nullable=False)
    source_url: Mapped[str] = mapped_column(String(300), nullable=False)
    disclosure_date: Mapped[str] = mapped_column(String(24), nullable=False)
    retrieved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
