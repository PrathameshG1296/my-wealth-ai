"""Personal financial profile (all fields optional, private notes encrypted) & full data export."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.calculations.engine import check_emergency_fund
from app.database import get_db
from app.models import (
    DeviceSession,
    FinancialGoal,
    FinancialProfile,
    OwnerAccount,
    PaperTradeOrder,
    PortfolioHolding,
    SipPlan,
)
from app.security import decrypt_text, encrypt_text, get_unlocked_owner, log_security_event

router = APIRouter(prefix="/api/profile", tags=["Financial Profile"])


class FinancialProfileUpdate(BaseModel):
    monthly_income_inr: Optional[float] = None
    monthly_expenses_inr: Optional[float] = None
    total_savings_inr: Optional[float] = None
    loans_emi_monthly_inr: Optional[float] = None
    total_debt_outstanding_inr: Optional[float] = None
    emergency_fund_inr: Optional[float] = None
    existing_investments_inr: Optional[float] = None
    monthly_investment_capacity_inr: Optional[float] = None
    investment_horizon_years: Optional[int] = None
    risk_tolerance: Optional[str] = None
    primary_goals: Optional[list[str]] = None
    private_notes: Optional[str] = None


def _serialize_profile(profile: Optional[FinancialProfile]) -> dict:
    if not profile:
        return {
            "monthly_income_inr": None,
            "monthly_expenses_inr": None,
            "total_savings_inr": None,
            "loans_emi_monthly_inr": None,
            "total_debt_outstanding_inr": None,
            "emergency_fund_inr": None,
            "existing_investments_inr": None,
            "monthly_investment_capacity_inr": None,
            "investment_horizon_years": None,
            "risk_tolerance": None,
            "primary_goals": [],
            "private_notes": "",
            "emergency_fund_assessment": None,
            "estimated_monthly_surplus_inr": None,
        }

    goals_list = []
    if profile.primary_goals_json:
        try:
            goals_list = json.loads(profile.primary_goals_json)
        except Exception:
            goals_list = []

    ef_assessment = None
    if profile.monthly_expenses_inr is not None:
        ef_assessment = check_emergency_fund(
            monthly_expenses_inr=profile.monthly_expenses_inr or 0.0,
            monthly_emi_inr=profile.loans_emi_monthly_inr or 0.0,
            current_emergency_fund_inr=profile.emergency_fund_inr or 0.0,
        )

    surplus = None
    if profile.monthly_income_inr is not None and profile.monthly_expenses_inr is not None:
        surplus = round(
            profile.monthly_income_inr - profile.monthly_expenses_inr - (profile.loans_emi_monthly_inr or 0.0),
            2,
        )

    return {
        "monthly_income_inr": profile.monthly_income_inr,
        "monthly_expenses_inr": profile.monthly_expenses_inr,
        "total_savings_inr": profile.total_savings_inr,
        "loans_emi_monthly_inr": profile.loans_emi_monthly_inr,
        "total_debt_outstanding_inr": profile.total_debt_outstanding_inr,
        "emergency_fund_inr": profile.emergency_fund_inr,
        "existing_investments_inr": profile.existing_investments_inr,
        "monthly_investment_capacity_inr": profile.monthly_investment_capacity_inr,
        "investment_horizon_years": profile.investment_horizon_years,
        "risk_tolerance": profile.risk_tolerance,
        "primary_goals": goals_list,
        "private_notes": decrypt_text(profile.encrypted_private_notes) or "",
        "emergency_fund_assessment": ef_assessment,
        "estimated_monthly_surplus_inr": surplus,
        "updated_at": profile.updated_at.isoformat() if profile.updated_at else None,
    }


@router.get("")
def get_profile(
    ctx: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner),
    db: Session = Depends(get_db),
):
    owner, _ = ctx
    profile = db.query(FinancialProfile).filter(FinancialProfile.owner_id == owner.id).first()
    return _serialize_profile(profile)


@router.put("")
def update_profile(
    payload: FinancialProfileUpdate,
    ctx: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner),
    db: Session = Depends(get_db),
):
    owner, _ = ctx
    profile = db.query(FinancialProfile).filter(FinancialProfile.owner_id == owner.id).first()
    if not profile:
        profile = FinancialProfile(owner_id=owner.id)
        db.add(profile)

    data = payload.model_dump(exclude_unset=True)
    for field in [
        "monthly_income_inr",
        "monthly_expenses_inr",
        "total_savings_inr",
        "loans_emi_monthly_inr",
        "total_debt_outstanding_inr",
        "emergency_fund_inr",
        "existing_investments_inr",
        "monthly_investment_capacity_inr",
        "investment_horizon_years",
        "risk_tolerance",
    ]:
        if field in data:
            setattr(profile, field, data[field])

    if "primary_goals" in data:
        profile.primary_goals_json = json.dumps(data["primary_goals"] or [])
    if "private_notes" in data:
        profile.encrypted_private_notes = encrypt_text(data["private_notes"] or "")

    db.commit()
    db.refresh(profile)
    return _serialize_profile(profile)


@router.get("/export")
def export_all_owner_data(
    request: Request,
    ctx: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner),
    db: Session = Depends(get_db),
):
    """Export all owner data cleanly for privacy portability."""
    owner, session = ctx
    profile = db.query(FinancialProfile).filter(FinancialProfile.owner_id == owner.id).first()
    holdings = db.query(PortfolioHolding).filter(PortfolioHolding.owner_id == owner.id).all()
    sips = db.query(SipPlan).filter(SipPlan.owner_id == owner.id).all()
    goals = db.query(FinancialGoal).filter(FinancialGoal.owner_id == owner.id).all()
    paper = db.query(PaperTradeOrder).filter(PaperTradeOrder.owner_id == owner.id).all()

    log_security_event(db, "DATA_EXPORTED", "Owner exported complete financial vault JSON.", "INFO", request, session.device_name)

    return {
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "owner": {"full_name": owner.full_name, "email": owner.email, "preferred_language": owner.preferred_language},
        "financial_profile": _serialize_profile(profile),
        "portfolio_holdings": [
            {
                "id": h.id,
                "asset_category": h.asset_category,
                "symbol_or_code": h.symbol_or_code,
                "name": h.name,
                "quantity": h.quantity,
                "avg_buy_price_inr": h.avg_buy_price_inr,
                "current_price_inr": h.current_price_inr,
                "purchase_date": h.purchase_date,
                "sector_or_scheme_type": h.sector_or_scheme_type,
            }
            for h in holdings
        ],
        "sip_plans": [
            {
                "id": s.id,
                "fund_name": s.fund_name,
                "monthly_amount_inr": s.monthly_amount_inr,
                "step_up_pct_yearly": s.step_up_pct_yearly,
                "expected_annual_return_pct": s.expected_annual_return_pct,
                "duration_years": s.duration_years,
            }
            for s in sips
        ],
        "financial_goals": [
            {
                "id": g.id,
                "title": g.title,
                "target_amount_inr": g.target_amount_inr,
                "current_saved_inr": g.current_saved_inr,
                "target_years": g.target_years,
            }
            for g in goals
        ],
        "paper_trades": [
            {
                "id": p.id,
                "symbol": p.symbol,
                "side": p.side,
                "quantity": p.quantity,
                "price_inr": p.price_inr,
                "total_inr": p.total_inr,
                "created_at": p.created_at.isoformat(),
            }
            for p in paper
        ],
    }
