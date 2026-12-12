"""Financial calculators, portfolio management, SIP manager, goals, paper trading, and wealth reports."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.calculations.engine import (
    calculate_asset_allocation,
    calculate_cagr,
    calculate_compound_interest,
    calculate_goal_plan,
    calculate_inflation_impact,
    calculate_profit_loss,
    calculate_retirement_projection,
    calculate_risk_metrics,
    calculate_simple_interest,
    calculate_sip,
    calculate_sip_scenarios,
    calculate_step_up_sip,
    calculate_xirr,
    check_emergency_fund,
    detect_portfolio_overlap,
    estimate_indian_tax,
    run_historical_backtest,
)
from app.data.sources import DEMO_EDUCATIONAL_STOCKS, DEMO_MACRO_INDICATORS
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
from app.security import get_unlocked_owner

router = APIRouter(prefix="/api", tags=["Financial Engine & Portfolio"])

PAPER_TRADING_INITIAL_CASH_INR = 1_000_000.0  # ₹10,00,000 virtual practice capital


class SipCalcRequest(BaseModel):
    monthly_investment_inr: float = Field(ge=0)
    annual_return_pct: float = Field(ge=-50, le=100)
    years: int = Field(ge=1, le=60)
    step_up_pct_yearly: float = Field(default=0.0, ge=0, le=50)
    inflation_pct: float = Field(default=6.0, ge=0, le=30)


class InterestCalcRequest(BaseModel):
    principal_inr: float = Field(ge=0)
    annual_rate_pct: float = Field(ge=0, le=100)
    years: float = Field(ge=0, le=60)
    compounding_frequency: int = Field(default=1, ge=1, le=365)


class CagrCalcRequest(BaseModel):
    beginning_value_inr: float = Field(gt=0)
    ending_value_inr: float = Field(ge=0)
    years: float = Field(gt=0)


class XirrCashflowItem(BaseModel):
    date: str
    amount: float


class XirrCalcRequest(BaseModel):
    cashflows: list[XirrCashflowItem]


class PnlCalcRequest(BaseModel):
    quantity: float = Field(ge=0)
    buy_price_inr: float = Field(ge=0)
    current_or_sell_price_inr: float = Field(ge=0)
    charges_inr: float = Field(default=0.0, ge=0)


class InflationCalcRequest(BaseModel):
    amount_today_inr: float = Field(ge=0)
    annual_inflation_pct: float = Field(default=6.0, ge=0, le=30)
    years: int = Field(ge=0, le=60)


class TaxCalcRequest(BaseModel):
    asset_type: str = "equity"
    gain_inr: float
    holding_months: int = Field(ge=0)
    income_slab_pct: float = Field(default=20.0, ge=0, le=45)


class RiskCalcRequest(BaseModel):
    periodic_returns_pct: list[float]
    periods_per_year: int = Field(default=12, ge=1, le=252)
    risk_free_annual_pct: float = 6.5


class RetirementCalcRequest(BaseModel):
    current_age: int = Field(ge=18, le=80)
    retirement_age: int = Field(ge=25, le=90)
    life_expectancy_age: int = Field(ge=50, le=110)
    monthly_expense_today_inr: float = Field(gt=0)
    current_retirement_savings_inr: float = Field(default=0.0, ge=0)
    inflation_pct: float = 6.0
    pre_retirement_return_pct: float = 11.0
    post_retirement_return_pct: float = 7.5


class GoalCalcRequest(BaseModel):
    target_amount_today_inr: float = Field(gt=0)
    years: int = Field(ge=1, le=60)
    current_saved_inr: float = Field(default=0.0, ge=0)
    expected_return_pct: float = 11.0
    inflation_pct: float = 6.0


class BacktestRequest(BaseModel):
    monthly_sip_inr: float = Field(gt=0)
    annual_returns_pct: Optional[list[float]] = None
    benchmark_name: str = "Nifty 50 Reference 10Y Sequence"


class HoldingCreate(BaseModel):
    asset_category: str = Field(pattern="^(stock|mutual_fund|gold|silver|fd|bond|cash|other)$")
    symbol_or_code: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=180)
    quantity: float = Field(gt=0)
    avg_buy_price_inr: float = Field(ge=0)
    current_price_inr: Optional[float] = Field(default=None, ge=0)
    purchase_date: Optional[str] = None
    sector_or_scheme_type: str = "General"


class SipPlanCreate(BaseModel):
    fund_name: str = Field(min_length=2, max_length=180)
    scheme_code: Optional[str] = None
    monthly_amount_inr: float = Field(gt=0)
    step_up_pct_yearly: float = Field(default=0.0, ge=0, le=50)
    expected_annual_return_pct: float = Field(default=12.0, ge=0, le=40)
    duration_years: int = Field(default=10, ge=1, le=50)
    sip_day_of_month: int = Field(default=5, ge=1, le=28)


class GoalCreate(BaseModel):
    title: str = Field(min_length=2, max_length=180)
    target_amount_inr: float = Field(gt=0)
    current_saved_inr: float = Field(default=0.0, ge=0)
    target_years: int = Field(ge=1, le=50)
    expected_return_pct: float = Field(default=10.0, ge=0, le=35)
    inflation_pct: float = Field(default=6.0, ge=0, le=20)
    priority: str = Field(default="HIGH", pattern="^(HIGH|MEDIUM|LOW)$")


class PaperTradeRequest(BaseModel):
    symbol: str
    side: str = Field(pattern="^(BUY|SELL)$")
    quantity: float = Field(gt=0)
    price_inr: Optional[float] = Field(default=None, gt=0)


# ---- Deterministic Calculator Endpoints ----
@router.post("/calc/sip")
def api_calc_sip(req: SipCalcRequest, _: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner)):
    if req.step_up_pct_yearly > 0:
        return calculate_step_up_sip(req.monthly_investment_inr, req.step_up_pct_yearly, req.annual_return_pct, req.years, req.inflation_pct)
    return calculate_sip(req.monthly_investment_inr, req.annual_return_pct, req.years, req.inflation_pct)


class SipScenarioRequest(BaseModel):
    monthly_investment_inr: float = Field(gt=0)
    years: int = Field(ge=1, le=60)
    base_return_pct: float = Field(default=12.0, ge=2, le=30)
    inflation_pct: float = Field(default=6.0, ge=0, le=20)
    goal_target_inr: Optional[float] = Field(default=None, gt=0)


@router.post("/calc/sip-scenarios")
def api_calc_sip_scenarios(req: SipScenarioRequest, _: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner)):
    return calculate_sip_scenarios(
        req.monthly_investment_inr,
        req.years,
        req.base_return_pct,
        req.inflation_pct,
        req.goal_target_inr,
    )


@router.post("/calc/compound")
def api_calc_compound(req: InterestCalcRequest, _: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner)):
    return calculate_compound_interest(req.principal_inr, req.annual_rate_pct, req.years, req.compounding_frequency)


@router.post("/calc/simple")
def api_calc_simple(req: InterestCalcRequest, _: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner)):
    return calculate_simple_interest(req.principal_inr, req.annual_rate_pct, req.years)


@router.post("/calc/cagr")
def api_calc_cagr(req: CagrCalcRequest, _: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner)):
    return calculate_cagr(req.beginning_value_inr, req.ending_value_inr, req.years)


@router.post("/calc/xirr")
def api_calc_xirr(req: XirrCalcRequest, _: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner)):
    try:
        return calculate_xirr([(c.date, c.amount) for c in req.cashflows])
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/calc/pnl")
def api_calc_pnl(req: PnlCalcRequest, _: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner)):
    return calculate_profit_loss(req.quantity, req.buy_price_inr, req.current_or_sell_price_inr, req.charges_inr)


@router.post("/calc/inflation")
def api_calc_inflation(req: InflationCalcRequest, _: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner)):
    return calculate_inflation_impact(req.amount_today_inr, req.annual_inflation_pct, req.years)


@router.post("/calc/tax")
def api_calc_tax(req: TaxCalcRequest, _: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner)):
    return estimate_indian_tax(req.asset_type, req.gain_inr, req.holding_months, req.income_slab_pct)


@router.post("/calc/risk")
def api_calc_risk(req: RiskCalcRequest, _: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner)):
    try:
        return calculate_risk_metrics(req.periodic_returns_pct, req.periods_per_year, req.risk_free_annual_pct)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/calc/retirement")
def api_calc_retirement(req: RetirementCalcRequest, _: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner)):
    try:
        return calculate_retirement_projection(
            req.current_age,
            req.retirement_age,
            req.life_expectancy_age,
            req.monthly_expense_today_inr,
            req.current_retirement_savings_inr,
            req.inflation_pct,
            req.pre_retirement_return_pct,
            req.post_retirement_return_pct,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/calc/goal")
def api_calc_goal(req: GoalCalcRequest, _: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner)):
    return calculate_goal_plan(req.target_amount_today_inr, req.years, req.current_saved_inr, req.expected_return_pct, req.inflation_pct)


@router.post("/calc/backtest")
def api_calc_backtest(req: BacktestRequest, _: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner)):
    seq = req.annual_returns_pct or DEMO_MACRO_INDICATORS["nifty50_historical_annual_returns_pct"]
    return run_historical_backtest(req.monthly_sip_inr, seq, req.benchmark_name)


# ---- Portfolio CRUD + Allocation & Overlap ----
@router.get("/portfolio")
def get_portfolio(
    ctx: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner),
    db: Session = Depends(get_db),
):
    owner, _ = ctx
    rows = db.query(PortfolioHolding).filter(PortfolioHolding.owner_id == owner.id).order_by(PortfolioHolding.created_at.desc()).all()
    items = [
        {
            "id": r.id,
            "asset_category": r.asset_category,
            "symbol_or_code": r.symbol_or_code,
            "name": r.name,
            "quantity": r.quantity,
            "avg_buy_price_inr": r.avg_buy_price_inr,
            "current_price_inr": r.current_price_inr if r.current_price_inr is not None else r.avg_buy_price_inr,
            "purchase_date": r.purchase_date,
            "sector_or_scheme_type": r.sector_or_scheme_type,
            "pnl": calculate_profit_loss(r.quantity, r.avg_buy_price_inr, r.current_price_inr if r.current_price_inr is not None else r.avg_buy_price_inr),
        }
        for r in rows
    ]
    return {
        "holdings": items,
        "allocation": calculate_asset_allocation(items),
        "overlap": detect_portfolio_overlap(items),
    }


@router.post("/portfolio", status_code=status.HTTP_201_CREATED)
def add_holding(
    payload: HoldingCreate,
    ctx: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner),
    db: Session = Depends(get_db),
):
    owner, _ = ctx
    item = PortfolioHolding(
        owner_id=owner.id,
        asset_category=payload.asset_category,
        symbol_or_code=payload.symbol_or_code.upper().strip(),
        name=payload.name.strip(),
        quantity=payload.quantity,
        avg_buy_price_inr=payload.avg_buy_price_inr,
        current_price_inr=payload.current_price_inr if payload.current_price_inr is not None else payload.avg_buy_price_inr,
        purchase_date=payload.purchase_date,
        sector_or_scheme_type=payload.sector_or_scheme_type,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return {"id": item.id, "message": "Holding added."}


@router.delete("/portfolio/{holding_id}")
def delete_holding(
    holding_id: str,
    ctx: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner),
    db: Session = Depends(get_db),
):
    owner, _ = ctx
    item = db.query(PortfolioHolding).filter(PortfolioHolding.id == holding_id, PortfolioHolding.owner_id == owner.id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Holding not found.")
    db.delete(item)
    db.commit()
    return {"deleted": True}


# ---- SIP Manager ----
@router.get("/sips")
def list_sips(ctx: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner), db: Session = Depends(get_db)):
    owner, _ = ctx
    rows = db.query(SipPlan).filter(SipPlan.owner_id == owner.id).order_by(SipPlan.created_at.desc()).all()
    items = []
    total_monthly = 0.0
    for s in rows:
        if s.is_active:
            total_monthly += s.monthly_amount_inr
        proj = (
            calculate_step_up_sip(s.monthly_amount_inr, s.step_up_pct_yearly, s.expected_annual_return_pct, s.duration_years)
            if s.step_up_pct_yearly > 0
            else calculate_sip(s.monthly_amount_inr, s.expected_annual_return_pct, s.duration_years)
        )
        items.append(
            {
                "id": s.id,
                "fund_name": s.fund_name,
                "scheme_code": s.scheme_code,
                "monthly_amount_inr": s.monthly_amount_inr,
                "step_up_pct_yearly": s.step_up_pct_yearly,
                "expected_annual_return_pct": s.expected_annual_return_pct,
                "duration_years": s.duration_years,
                "sip_day_of_month": s.sip_day_of_month,
                "is_active": s.is_active,
                "projection": proj,
            }
        )
    return {"sips": items, "total_monthly_commitment_inr": round(total_monthly, 2)}


@router.post("/sips", status_code=status.HTTP_201_CREATED)
def create_sip(
    payload: SipPlanCreate,
    ctx: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner),
    db: Session = Depends(get_db),
):
    owner, _ = ctx
    sip = SipPlan(
        owner_id=owner.id,
        fund_name=payload.fund_name.strip(),
        scheme_code=payload.scheme_code,
        monthly_amount_inr=payload.monthly_amount_inr,
        step_up_pct_yearly=payload.step_up_pct_yearly,
        expected_annual_return_pct=payload.expected_annual_return_pct,
        duration_years=payload.duration_years,
        sip_day_of_month=payload.sip_day_of_month,
    )
    db.add(sip)
    db.commit()
    db.refresh(sip)
    return {"id": sip.id}


@router.delete("/sips/{sip_id}")
def delete_sip(sip_id: str, ctx: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner), db: Session = Depends(get_db)):
    owner, _ = ctx
    sip = db.query(SipPlan).filter(SipPlan.id == sip_id, SipPlan.owner_id == owner.id).first()
    if not sip:
        raise HTTPException(status_code=404, detail="SIP plan not found.")
    db.delete(sip)
    db.commit()
    return {"deleted": True}


# ---- Financial Goals ----
@router.get("/goals")
def list_goals(ctx: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner), db: Session = Depends(get_db)):
    owner, _ = ctx
    rows = db.query(FinancialGoal).filter(FinancialGoal.owner_id == owner.id).order_by(FinancialGoal.created_at.desc()).all()
    items = []
    for g in rows:
        plan = calculate_goal_plan(g.target_amount_inr, g.target_years, g.current_saved_inr, g.expected_return_pct, g.inflation_pct)
        items.append(
            {
                "id": g.id,
                "title": g.title,
                "target_amount_inr": g.target_amount_inr,
                "current_saved_inr": g.current_saved_inr,
                "target_years": g.target_years,
                "expected_return_pct": g.expected_return_pct,
                "inflation_pct": g.inflation_pct,
                "priority": g.priority,
                "plan": plan,
            }
        )
    return {"goals": items}


@router.post("/goals", status_code=status.HTTP_201_CREATED)
def create_goal(payload: GoalCreate, ctx: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner), db: Session = Depends(get_db)):
    owner, _ = ctx
    goal = FinancialGoal(
        owner_id=owner.id,
        title=payload.title.strip(),
        target_amount_inr=payload.target_amount_inr,
        current_saved_inr=payload.current_saved_inr,
        target_years=payload.target_years,
        expected_return_pct=payload.expected_return_pct,
        inflation_pct=payload.inflation_pct,
        priority=payload.priority,
    )
    db.add(goal)
    db.commit()
    db.refresh(goal)
    return {"id": goal.id}


@router.delete("/goals/{goal_id}")
def delete_goal(goal_id: str, ctx: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner), db: Session = Depends(get_db)):
    owner, _ = ctx
    goal = db.query(FinancialGoal).filter(FinancialGoal.id == goal_id, FinancialGoal.owner_id == owner.id).first()
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found.")
    db.delete(goal)
    db.commit()
    return {"deleted": True}


# ---- Paper Trading (Zero Real Money) ----
def _compute_paper_state(orders: list[PaperTradeOrder]) -> dict:
    cash = PAPER_TRADING_INITIAL_CASH_INR
    positions: dict[str, dict] = {}
    for o in orders:
        if o.side == "BUY":
            cash -= o.total_inr
            pos = positions.setdefault(o.symbol, {"symbol": o.symbol, "name": o.name, "quantity": 0.0, "total_cost": 0.0})
            pos["quantity"] += o.quantity
            pos["total_cost"] += o.total_inr
        else:
            cash += o.total_inr
            pos = positions.get(o.symbol)
            if pos and pos["quantity"] > 0:
                avg_cost = pos["total_cost"] / pos["quantity"]
                pos["quantity"] = max(0.0, pos["quantity"] - o.quantity)
                pos["total_cost"] = pos["quantity"] * avg_cost

    active_positions = []
    holdings_val = 0.0
    for sym, pos in positions.items():
        if pos["quantity"] > 1e-6:
            avg_price = pos["total_cost"] / pos["quantity"]
            ref_price = DEMO_EDUCATIONAL_STOCKS.get(sym, {}).get("price_inr", avg_price)
            cur_val = pos["quantity"] * ref_price
            holdings_val += cur_val
            active_positions.append(
                {
                    "symbol": sym,
                    "name": pos["name"],
                    "quantity": round(pos["quantity"], 4),
                    "avg_buy_price_inr": round(avg_price, 2),
                    "reference_price_inr": round(ref_price, 2),
                    "current_value_inr": round(cur_val, 2),
                    "pnl_inr": round(cur_val - pos["total_cost"], 2),
                }
            )
    return {
        "mode": "VIRTUAL_PAPER_TRADING_ONLY",
        "initial_virtual_capital_inr": PAPER_TRADING_INITIAL_CASH_INR,
        "virtual_cash_inr": round(cash, 2),
        "holdings_value_inr": round(holdings_val, 2),
        "total_virtual_equity_inr": round(cash + holdings_val, 2),
        "positions": active_positions,
        "orders": [
            {
                "id": o.id,
                "symbol": o.symbol,
                "name": o.name,
                "side": o.side,
                "quantity": o.quantity,
                "price_inr": o.price_inr,
                "total_inr": o.total_inr,
                "price_source": o.price_source,
                "created_at": o.created_at.isoformat(),
            }
            for o in reversed(orders)
        ],
    }


@router.get("/paper-trade")
def get_paper_trading(ctx: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner), db: Session = Depends(get_db)):
    owner, _ = ctx
    orders = db.query(PaperTradeOrder).filter(PaperTradeOrder.owner_id == owner.id).order_by(PaperTradeOrder.created_at.asc()).all()
    return _compute_paper_state(orders)


@router.post("/paper-trade", status_code=status.HTTP_201_CREATED)
def place_paper_trade(
    payload: PaperTradeRequest,
    ctx: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner),
    db: Session = Depends(get_db),
):
    owner, _ = ctx
    sym = payload.symbol.upper().strip()
    if "." not in sym:
        sym = f"{sym}.NS"

    ref = DEMO_EDUCATIONAL_STOCKS.get(sym)
    price = payload.price_inr or (ref["price_inr"] if ref else None)
    if price is None:
        raise HTTPException(status_code=400, detail="Provide a valid price_inr or choose a supported reference symbol.")

    orders = db.query(PaperTradeOrder).filter(PaperTradeOrder.owner_id == owner.id).order_by(PaperTradeOrder.created_at.asc()).all()
    state = _compute_paper_state(orders)
    total_cost = round(payload.quantity * price, 2)

    if payload.side == "BUY" and total_cost > state["virtual_cash_inr"]:
        raise HTTPException(status_code=400, detail="Insufficient virtual cash for this paper trade.")
    if payload.side == "SELL":
        held = next((p["quantity"] for p in state["positions"] if p["symbol"] == sym), 0.0)
        if payload.quantity > held:
            raise HTTPException(status_code=400, detail=f"Cannot sell {payload.quantity} units; you hold {held} virtual units.")

    order = PaperTradeOrder(
        owner_id=owner.id,
        symbol=sym,
        name=ref["name"] if ref else sym,
        side=payload.side,
        quantity=payload.quantity,
        price_inr=price,
        total_inr=total_cost,
        price_source="DEMO_EDUCATIONAL" if ref and not payload.price_inr else "USER_SPECIFIED_PRACTICE",
    )
    db.add(order)
    db.commit()
    orders.append(order)
    return _compute_paper_state(orders)


# ---- Wealth Summary & Printable Report ----
@router.get("/wealth/summary")
def wealth_summary(ctx: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner), db: Session = Depends(get_db)):
    owner, _ = ctx
    profile = db.query(FinancialProfile).filter(FinancialProfile.owner_id == owner.id).first()
    holdings = db.query(PortfolioHolding).filter(PortfolioHolding.owner_id == owner.id).all()
    sips = db.query(SipPlan).filter(SipPlan.owner_id == owner.id, SipPlan.is_active.is_(True)).all()
    goals = db.query(FinancialGoal).filter(FinancialGoal.owner_id == owner.id).all()

    h_dicts = [
        {
            "asset_category": h.asset_category,
            "symbol_or_code": h.symbol_or_code,
            "name": h.name,
            "quantity": h.quantity,
            "avg_buy_price_inr": h.avg_buy_price_inr,
            "current_price_inr": h.current_price_inr,
            "sector_or_scheme_type": h.sector_or_scheme_type,
        }
        for h in holdings
    ]
    alloc = calculate_asset_allocation(h_dicts)
    overlap = detect_portfolio_overlap(h_dicts)

    cash_savings = float(profile.total_savings_inr or 0.0) if profile else 0.0
    efund = float(profile.emergency_fund_inr or 0.0) if profile else 0.0
    debt = float(profile.total_debt_outstanding_inr or 0.0) if profile else 0.0
    portfolio_val = alloc["total_current_value_inr"]
    gross_assets = portfolio_val + cash_savings + efund
    net_worth = gross_assets - debt

    ef_status = None
    if profile and profile.monthly_expenses_inr is not None:
        ef_status = check_emergency_fund(
            profile.monthly_expenses_inr or 0.0,
            profile.loans_emi_monthly_inr or 0.0,
            efund,
        )

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "owner_name": owner.full_name,
        "actual_recorded": {
            "portfolio_value_inr": round(portfolio_val, 2),
            "portfolio_invested_inr": alloc["total_invested_inr"],
            "portfolio_pnl_inr": alloc["total_pnl_inr"],
            "cash_and_bank_savings_inr": round(cash_savings, 2),
            "emergency_fund_inr": round(efund, 2),
            "total_debt_inr": round(debt, 2),
            "gross_assets_inr": round(gross_assets, 2),
            "net_worth_inr": round(net_worth, 2),
            "active_monthly_sip_inr": round(sum(s.monthly_amount_inr for s in sips), 2),
            "goals_count": len(goals),
            "holdings_count": len(holdings),
        },
        "allocation": alloc,
        "overlap": overlap,
        "emergency_fund_assessment": ef_status,
    }
