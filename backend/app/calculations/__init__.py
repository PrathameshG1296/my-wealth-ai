"""Deterministic Financial Calculation Engine for MY WEALTH AI."""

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

__all__ = [
    "calculate_sip",
    "calculate_step_up_sip",
    "calculate_compound_interest",
    "calculate_simple_interest",
    "calculate_cagr",
    "calculate_xirr",
    "calculate_profit_loss",
    "calculate_asset_allocation",
    "detect_portfolio_overlap",
    "calculate_inflation_impact",
    "estimate_indian_tax",
    "calculate_risk_metrics",
    "calculate_retirement_projection",
    "calculate_goal_plan",
    "check_emergency_fund",
    "run_historical_backtest",
]
