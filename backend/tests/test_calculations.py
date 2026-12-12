"""Independent verification tests for the deterministic financial calculation engine."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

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
    calculate_step_up_sip,
    calculate_xirr,
    check_emergency_fund,
    detect_portfolio_overlap,
    estimate_indian_tax,
    run_historical_backtest,
)


def test_sip_zero_return_and_standard_return():
    zero = calculate_sip(1000, 0, 5)
    assert zero["total_invested_inr"] == 60000.0
    assert zero["projected_future_value_inr"] == 60000.0

    # Standard ₹5,000/month for 10 years @ 12% nominal
    std = calculate_sip(5000, 12, 10)
    assert std["total_invested_inr"] == 600000.0
    # Annuity-due formula check: 5000 * (((1.01^120 - 1)/0.01) * 1.01) = 1,161,695.38
    assert std["projected_future_value_inr"] == pytest.approx(1161695.38, abs=1.0)
    assert len(std["yearly_schedule"]) == 10
    assert std["value_type"] == "ESTIMATED_PROJECTION"


def test_step_up_sip_exceeds_flat_sip():
    flat = calculate_sip(5000, 12, 10)
    step = calculate_step_up_sip(5000, 10, 12, 10)
    assert step["total_invested_inr"] > flat["total_invested_inr"]
    assert step["projected_future_value_inr"] > flat["projected_future_value_inr"]


def test_compound_and_simple_interest():
    si = calculate_simple_interest(100000, 8, 5)
    assert si["interest_earned_inr"] == 40000.0
    assert si["maturity_amount_inr"] == 140000.0

    ci = calculate_compound_interest(100000, 8, 5, compounding_frequency=1)
    assert ci["maturity_amount_inr"] == pytest.approx(146932.81, abs=0.05)


def test_cagr_and_xirr():
    # Doubling in 6 years -> ~12.25% CAGR
    res = calculate_cagr(100000, 200000, 6)
    assert res["cagr_pct"] == pytest.approx(12.25, abs=0.02)
    assert res["absolute_return_pct"] == 100.0

    # Exact 1-year 10% XIRR
    xirr = calculate_xirr([("2025-01-01", -100000), ("2026-01-01", 110000)])
    assert xirr["xirr_pct"] == pytest.approx(10.0, abs=0.05)


def test_profit_loss_and_inflation():
    pnl = calculate_profit_loss(10, 1000, 1250, charges_inr=50)
    assert pnl["invested_inr"] == 10050.0
    assert pnl["current_value_inr"] == 12500.0
    assert pnl["profit_loss_inr"] == 2450.0

    inf = calculate_inflation_impact(100000, 6, 10)
    assert inf["future_cost_equivalent_inr"] == pytest.approx(179084.77, abs=0.5)
    assert inf["purchasing_power_of_cash_inr"] == pytest.approx(55839.48, abs=0.5)


def test_indian_tax_estimates():
    # Equity LTCG under ₹1.25L exemption -> 0 tax
    ltcg_exempt = estimate_indian_tax("equity", 100000, 15)
    assert ltcg_exempt["total_estimated_tax_inr"] == 0.0

    # Equity STCG -> 20% + 4% cess = 20.8%
    stcg = estimate_indian_tax("stock", 100000, 6)
    assert stcg["total_estimated_tax_inr"] == pytest.approx(20800.0, abs=0.1)


def test_allocation_overlap_and_risk():
    holdings = [
        {"asset_category": "stock", "symbol_or_code": "HDFCBANK", "name": "HDFC Bank", "quantity": 10, "avg_buy_price_inr": 1500, "current_price_inr": 1700},
        {"asset_category": "mutual_fund", "symbol_or_code": "120716", "name": "UTI Nifty 50 Index Fund", "quantity": 100, "avg_buy_price_inr": 140, "current_price_inr": 160},
        {"asset_category": "mutual_fund", "symbol_or_code": "120717", "name": "HDFC Top 100 Large Cap Fund", "quantity": 100, "avg_buy_price_inr": 140, "current_price_inr": 160},
    ]
    alloc = calculate_asset_allocation(holdings)
    assert alloc["total_current_value_inr"] == 49000.0
    overlap = detect_portfolio_overlap(holdings)
    assert overlap["overlap_risk"] == "HIGH"

    risk = calculate_risk_metrics([1.2, -0.5, 2.1, 1.8, -1.2, 0.9])
    assert risk["annualized_volatility_pct"] > 0
    assert risk["max_drawdown_pct"] > 0


def test_retirement_goal_emergency_and_backtest():
    ef = check_emergency_fund(30000, 10000, 80000)
    assert ef["months_covered"] == 2.0
    assert ef["status"] == "CRITICAL_SHORTFALL"

    ret = calculate_retirement_projection(30, 60, 85, 40000, 500000)
    assert ret["target_retirement_corpus_inr"] > 0
    assert ret["required_monthly_sip_inr"] > 0

    goal = calculate_goal_plan(1000000, 10, 100000)
    assert goal["inflation_adjusted_target_inr"] > 1000000
    assert goal["required_monthly_sip_inr"] > 0

    bt = run_historical_backtest(5000, [10.0, -5.0, 15.0, 12.0])
    assert bt["sip_total_invested_inr"] == 240000.0
    assert len(bt["timeline"]) == 4
