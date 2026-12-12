"""Deterministic Python financial calculation engine.

All calculations use deterministic math (NumPy/Pandas + closed-form or root-finding solvers),
never relying on LLMs. Every projection clearly marks itself as ESTIMATE vs ACTUAL.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Sequence

import numpy as np
import pandas as pd


def _r2(val: float) -> float:
    return round(float(val), 2)


def calculate_sip(
    monthly_investment_inr: float,
    annual_return_pct: float,
    years: int,
    inflation_pct: float = 6.0,
) -> dict[str, Any]:
    """Standard monthly SIP future value (annuity-due: invested at start of each month)."""
    if monthly_investment_inr < 0 or years <= 0:
        raise ValueError("Monthly investment must be non-negative and years must be positive.")
    months = years * 12
    monthly_rate = (annual_return_pct / 100.0) / 12.0
    total_invested = monthly_investment_inr * months

    if abs(monthly_rate) < 1e-12:
        future_value = total_invested
    else:
        future_value = (
            monthly_investment_inr
            * (((1.0 + monthly_rate) ** months - 1.0) / monthly_rate)
            * (1.0 + monthly_rate)
        )

    estimated_gain = future_value - total_invested
    real_value = future_value / ((1.0 + inflation_pct / 100.0) ** years)

    yearly_schedule: list[dict[str, float | int]] = []
    running_val = 0.0
    for yr in range(1, years + 1):
        for _ in range(12):
            running_val = (running_val + monthly_investment_inr) * (1.0 + monthly_rate)
        invested_so_far = monthly_investment_inr * yr * 12
        yearly_schedule.append(
            {
                "year": yr,
                "invested_inr": _r2(invested_so_far),
                "projected_value_inr": _r2(running_val),
                "gain_inr": _r2(running_val - invested_so_far),
            }
        )

    return {
        "value_type": "ESTIMATED_PROJECTION",
        "monthly_investment_inr": _r2(monthly_investment_inr),
        "annual_return_pct": _r2(annual_return_pct),
        "years": years,
        "total_invested_inr": _r2(total_invested),
        "projected_future_value_inr": _r2(future_value),
        "estimated_wealth_gain_inr": _r2(estimated_gain),
        "inflation_adjusted_value_inr": _r2(real_value),
        "yearly_schedule": yearly_schedule,
    }


def calculate_step_up_sip(
    initial_monthly_inr: float,
    annual_step_up_pct: float,
    annual_return_pct: float,
    years: int,
    inflation_pct: float = 6.0,
) -> dict[str, Any]:
    """Monthly SIP with annual percentage increase in monthly contribution."""
    if initial_monthly_inr < 0 or years <= 0:
        raise ValueError("Initial monthly investment must be non-negative and years must be positive.")
    monthly_rate = (annual_return_pct / 100.0) / 12.0
    corpus = 0.0
    total_invested = 0.0
    yearly_schedule: list[dict[str, float | int]] = []

    current_monthly = initial_monthly_inr
    for yr in range(1, years + 1):
        for _ in range(12):
            corpus = (corpus + current_monthly) * (1.0 + monthly_rate)
            total_invested += current_monthly
        yearly_schedule.append(
            {
                "year": yr,
                "monthly_sip_inr": _r2(current_monthly),
                "invested_inr": _r2(total_invested),
                "projected_value_inr": _r2(corpus),
                "gain_inr": _r2(corpus - total_invested),
            }
        )
        current_monthly = current_monthly * (1.0 + annual_step_up_pct / 100.0)

    real_value = corpus / ((1.0 + inflation_pct / 100.0) ** years)
    return {
        "value_type": "ESTIMATED_PROJECTION",
        "initial_monthly_inr": _r2(initial_monthly_inr),
        "annual_step_up_pct": _r2(annual_step_up_pct),
        "annual_return_pct": _r2(annual_return_pct),
        "years": years,
        "total_invested_inr": _r2(total_invested),
        "projected_future_value_inr": _r2(corpus),
        "estimated_wealth_gain_inr": _r2(corpus - total_invested),
        "inflation_adjusted_value_inr": _r2(real_value),
        "yearly_schedule": yearly_schedule,
    }


def calculate_compound_interest(
    principal_inr: float,
    annual_rate_pct: float,
    years: float,
    compounding_frequency: int = 1,
) -> dict[str, Any]:
    """Standard compound interest: A = P * (1 + r/n)^(n*t)."""
    if principal_inr < 0 or years < 0 or compounding_frequency <= 0:
        raise ValueError("Principal, years, and compounding frequency must be valid non-negative/positive numbers.")
    r = annual_rate_pct / 100.0
    n = compounding_frequency
    amount = principal_inr * ((1.0 + r / n) ** (n * years))
    return {
        "value_type": "ESTIMATED_PROJECTION",
        "principal_inr": _r2(principal_inr),
        "annual_rate_pct": _r2(annual_rate_pct),
        "years": years,
        "compounding_frequency": n,
        "maturity_amount_inr": _r2(amount),
        "interest_earned_inr": _r2(amount - principal_inr),
    }


def calculate_simple_interest(
    principal_inr: float,
    annual_rate_pct: float,
    years: float,
) -> dict[str, Any]:
    """Simple interest: SI = P * R * T / 100."""
    if principal_inr < 0 or years < 0:
        raise ValueError("Principal and years must be non-negative.")
    interest = principal_inr * (annual_rate_pct / 100.0) * years
    return {
        "value_type": "ESTIMATED_PROJECTION",
        "principal_inr": _r2(principal_inr),
        "annual_rate_pct": _r2(annual_rate_pct),
        "years": years,
        "interest_earned_inr": _r2(interest),
        "maturity_amount_inr": _r2(principal_inr + interest),
    }


def calculate_cagr(
    beginning_value_inr: float,
    ending_value_inr: float,
    years: float,
) -> dict[str, Any]:
    """Compound Annual Growth Rate: (Ending / Beginning)^(1/years) - 1."""
    if beginning_value_inr <= 0 or ending_value_inr < 0 or years <= 0:
        raise ValueError("Beginning value and years must be positive; ending value must be non-negative.")
    cagr = ((ending_value_inr / beginning_value_inr) ** (1.0 / years)) - 1.0
    return {
        "value_type": "ACTUAL_METRIC",
        "beginning_value_inr": _r2(beginning_value_inr),
        "ending_value_inr": _r2(ending_value_inr),
        "years": years,
        "cagr_pct": _r2(cagr * 100.0),
        "absolute_return_pct": _r2(((ending_value_inr - beginning_value_inr) / beginning_value_inr) * 100.0),
    }


def calculate_xirr(cashflows: Sequence[tuple[date | str, float]]) -> dict[str, Any]:
    """Extended Internal Rate of Return (XIRR) for irregular dated cashflows.

    Negative amounts = investments (outflows); positive amounts = redemptions/current value (inflows).
    """
    if len(cashflows) < 2:
        raise ValueError("At least two cashflows are required to calculate XIRR.")

    parsed: list[tuple[date, float]] = []
    for dt_raw, amt in cashflows:
        if isinstance(dt_raw, str):
            dt = datetime.strptime(dt_raw[:10], "%Y-%m-%d").date()
        else:
            dt = dt_raw
        parsed.append((dt, float(amt)))

    parsed.sort(key=lambda x: x[0])
    amounts = [a for _, a in parsed]
    if not (any(a < 0 for a in amounts) and any(a > 0 for a in amounts)):
        raise ValueError("XIRR requires at least one negative cashflow (investment) and one positive cashflow (value/return).")

    d0 = parsed[0][0]
    years_frac = np.array([(dt - d0).days / 365.0 for dt, _ in parsed], dtype=float)
    cf = np.array(amounts, dtype=float)

    def npv(rate: float) -> float:
        return float(np.sum(cf / np.power(1.0 + rate, years_frac)))

    # Robust bisection over [-0.99, 10.0]
    low, high = -0.99, 10.0
    f_low = npv(low)
    f_high = npv(high)

    if f_low * f_high > 0:
        # Try expanding upper bound
        for candidate_high in (50.0, 200.0):
            if f_low * npv(candidate_high) <= 0:
                high = candidate_high
                f_high = npv(high)
                break

    if f_low * f_high > 0:
        raise ValueError("Could not bracket a valid XIRR rate for these cashflows.")

    for _ in range(120):
        mid = (low + high) / 2.0
        f_mid = npv(mid)
        if abs(f_mid) < 1e-7 or (high - low) < 1e-9:
            rate = mid
            break
        if f_low * f_mid <= 0:
            high = mid
            f_high = f_mid
        else:
            low = mid
            f_low = f_mid
    else:
        rate = (low + high) / 2.0

    total_invested = sum(-a for a in amounts if a < 0)
    total_returned = sum(a for a in amounts if a > 0)
    return {
        "value_type": "ACTUAL_METRIC",
        "xirr_pct": _r2(rate * 100.0),
        "total_invested_inr": _r2(total_invested),
        "total_value_or_inflow_inr": _r2(total_returned),
        "net_profit_inr": _r2(total_returned - total_invested),
    }


def calculate_profit_loss(
    quantity: float,
    buy_price_inr: float,
    current_or_sell_price_inr: float,
    charges_inr: float = 0.0,
) -> dict[str, Any]:
    """Calculate exact profit/loss and percentage return."""
    if quantity < 0 or buy_price_inr < 0 or current_or_sell_price_inr < 0:
        raise ValueError("Quantity and prices must be non-negative.")
    invested = quantity * buy_price_inr + charges_inr
    current_value = quantity * current_or_sell_price_inr
    pnl = current_value - invested
    pnl_pct = (pnl / invested * 100.0) if invested > 0 else 0.0
    return {
        "value_type": "ACTUAL_METRIC",
        "invested_inr": _r2(invested),
        "current_value_inr": _r2(current_value),
        "profit_loss_inr": _r2(pnl),
        "profit_loss_pct": _r2(pnl_pct),
        "is_profit": pnl >= 0,
    }


def calculate_asset_allocation(holdings: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """Compute portfolio asset allocation across asset categories using Pandas."""
    if not holdings:
        return {
            "value_type": "ACTUAL_RECORDED",
            "total_invested_inr": 0.0,
            "total_current_value_inr": 0.0,
            "total_pnl_inr": 0.0,
            "total_pnl_pct": 0.0,
            "allocation": [],
            "concentration_warning": False,
        }

    rows = []
    for h in holdings:
        qty = float(h.get("quantity", 0.0))
        buy = float(h.get("avg_buy_price_inr", 0.0))
        cur = float(h.get("current_price_inr") if h.get("current_price_inr") is not None else buy)
        inv = qty * buy
        val = qty * cur
        rows.append(
            {
                "category": str(h.get("asset_category", "other")).lower(),
                "symbol": str(h.get("symbol_or_code", "")),
                "name": str(h.get("name", "")),
                "invested": inv,
                "current_value": val,
            }
        )

    df = pd.DataFrame(rows)
    total_inv = float(df["invested"].sum())
    total_val = float(df["current_value"].sum())

    grouped = df.groupby("category", as_index=False)[["invested", "current_value"]].sum()
    allocation = []
    max_weight = 0.0
    for _, row in grouped.iterrows():
        val = float(row["current_value"])
        inv = float(row["invested"])
        weight = (val / total_val * 100.0) if total_val > 0 else 0.0
        max_weight = max(max_weight, weight)
        allocation.append(
            {
                "category": row["category"],
                "invested_inr": _r2(inv),
                "current_value_inr": _r2(val),
                "weight_pct": _r2(weight),
                "pnl_inr": _r2(val - inv),
            }
        )

    allocation.sort(key=lambda x: x["current_value_inr"], reverse=True)
    single_holding_max_pct = (
        float((df["current_value"].max() / total_val) * 100.0) if total_val > 0 else 0.0
    )

    return {
        "value_type": "ACTUAL_RECORDED",
        "total_invested_inr": _r2(total_inv),
        "total_current_value_inr": _r2(total_val),
        "total_pnl_inr": _r2(total_val - total_inv),
        "total_pnl_pct": _r2(((total_val - total_inv) / total_inv * 100.0) if total_inv > 0 else 0.0),
        "allocation": allocation,
        "max_category_weight_pct": _r2(max_weight),
        "max_single_holding_weight_pct": _r2(single_holding_max_pct),
        "concentration_warning": max_weight > 75.0 or single_holding_max_pct > 35.0,
    }


# Known educational Indian fund-category benchmark stock overlap matrix
_FUND_STYLE_TOP_HOLDINGS: dict[str, set[str]] = {
    "nifty_50_index": {"HDFCBANK", "RELIANCE", "ICICIBANK", "INFY", "TCS", "LT", "ITC", "BHARTIARTL", "AXISBANK", "SBIN"},
    "large_cap": {"HDFCBANK", "ICICIBANK", "RELIANCE", "INFY", "TCS", "LT", "AXISBANK", "ITC", "KOTAKBANK", "SBIN"},
    "flexi_cap": {"HDFCBANK", "ICICIBANK", "INFY", "BAJFINANCE", "RELIANCE", "LT", "BHARTIARTL", "MARUTI"},
    "elss_tax_saver": {"HDFCBANK", "ICICIBANK", "RELIANCE", "INFY", "TCS", "AXISBANK", "SBIN", "SUNPHARMA"},
    "mid_cap": {"TRENT", "MAXHEALTH", "PERSISTENT", "COFORGE", "FEDERALBNK", "CUMMINSIND", "DIXON"},
    "small_cap": {"KPITTECH", "CDSL", "MCX", "KEI", "ANGELONE", "RADICO", "SUZLON"},
}


def detect_portfolio_overlap(holdings: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """Detect duplicate holdings, same-category mutual fund clustering, and direct stock vs fund overlap."""
    if not holdings:
        return {"overlap_pairs": [], "duplicate_symbols": [], "overlap_risk": "LOW"}

    symbol_counts: dict[str, int] = {}
    stock_symbols: set[str] = set()
    mf_holdings: list[dict[str, Any]] = []

    for h in holdings:
        sym = str(h.get("symbol_or_code", "")).upper().strip()
        cat = str(h.get("asset_category", "")).lower().strip()
        if sym:
            symbol_counts[sym] = symbol_counts.get(sym, 0) + 1
        if cat == "stock" and sym:
            stock_symbols.add(sym)
        elif cat == "mutual_fund":
            mf_holdings.append(h)

    duplicate_symbols = [s for s, c in symbol_counts.items() if c > 1]
    overlap_pairs: list[dict[str, Any]] = []

    def _infer_bucket(name_or_type: str) -> str:
        t = name_or_type.lower()
        if "nifty" in t or "index" in t or "sensex" in t:
            return "nifty_50_index"
        if "large" in t or "bluechip" in t:
            return "large_cap"
        if "elss" in t or "tax" in t:
            return "elss_tax_saver"
        if "mid" in t:
            return "mid_cap"
        if "small" in t:
            return "small_cap"
        return "flexi_cap"

    mf_buckets = [(m.get("name", "Mutual Fund"), _infer_bucket(f"{m.get('name', '')} {m.get('sector_or_scheme_type', '')}")) for m in mf_holdings]

    for i in range(len(mf_buckets)):
        for j in range(i + 1, len(mf_buckets)):
            name_a, b_a = mf_buckets[i]
            name_b, b_b = mf_buckets[j]
            set_a = _FUND_STYLE_TOP_HOLDINGS.get(b_a, set())
            set_b = _FUND_STYLE_TOP_HOLDINGS.get(b_b, set())
            shared = sorted(set_a & set_b)
            union = set_a | set_b
            pct = (len(shared) / len(union) * 100.0) if union else 0.0
            if pct >= 35.0:
                overlap_pairs.append(
                    {
                        "item_a": name_a,
                        "item_b": name_b,
                        "estimated_overlap_pct": _r2(pct),
                        "shared_typical_stocks": shared[:6],
                    }
                )

    for name_m, b_m in mf_buckets:
        shared_with_direct = sorted(stock_symbols & _FUND_STYLE_TOP_HOLDINGS.get(b_m, set()))
        if shared_with_direct:
            overlap_pairs.append(
                {
                    "item_a": "Direct Stocks",
                    "item_b": name_m,
                    "estimated_overlap_pct": _r2(min(100.0, len(shared_with_direct) * 15.0)),
                    "shared_typical_stocks": shared_with_direct,
                }
            )

    risk = "HIGH" if (duplicate_symbols or any(p["estimated_overlap_pct"] >= 60 for p in overlap_pairs)) else (
        "MODERATE" if overlap_pairs else "LOW"
    )
    return {
        "duplicate_symbols": duplicate_symbols,
        "overlap_pairs": overlap_pairs,
        "overlap_risk": risk,
        "note": "Mutual fund stock overlap is estimated using category top-constituent benchmarks when exact AMC monthly disclosures are not loaded.",
    }


def calculate_inflation_impact(
    amount_today_inr: float,
    annual_inflation_pct: float,
    years: int,
) -> dict[str, Any]:
    """Calculate future cost of today's expense AND purchasing power erosion of idle cash."""
    if amount_today_inr < 0 or years < 0:
        raise ValueError("Amount and years must be non-negative.")
    factor = (1.0 + annual_inflation_pct / 100.0) ** years
    future_cost = amount_today_inr * factor
    purchasing_power_today = amount_today_inr / factor if factor > 0 else amount_today_inr
    return {
        "value_type": "ESTIMATED_PROJECTION",
        "amount_today_inr": _r2(amount_today_inr),
        "annual_inflation_pct": _r2(annual_inflation_pct),
        "years": years,
        "future_cost_equivalent_inr": _r2(future_cost),
        "purchasing_power_of_cash_inr": _r2(purchasing_power_today),
        "purchasing_power_loss_pct": _r2((1.0 - (purchasing_power_today / amount_today_inr)) * 100.0 if amount_today_inr > 0 else 0.0),
    }


def estimate_indian_tax(
    asset_type: str,
    gain_inr: float,
    holding_months: int,
    income_slab_pct: float = 20.0,
) -> dict[str, Any]:
    """Estimate Indian capital gains / interest tax for educational planning (NOT formal tax filing advice)."""
    if gain_inr <= 0:
        return {
            "value_type": "ESTIMATED_TAX",
            "asset_type": asset_type,
            "gain_inr": _r2(gain_inr),
            "tax_category": "NO_TAX_ON_LOSS_OR_ZERO",
            "estimated_tax_inr": 0.0,
            "cess_inr": 0.0,
            "total_estimated_tax_inr": 0.0,
            "net_post_tax_gain_inr": _r2(gain_inr),
            "disclaimer": "Educational estimate only. Consult a Chartered Accountant for exact tax filing.",
        }

    kind = asset_type.lower().strip()
    exemption_used = 0.0
    if kind in {"equity", "stock", "equity_mf", "mutual_fund"}:
        if holding_months >= 12:
            tax_cat = "LTCG_EQUITY_12_5_PCT"
            exemption_used = min(gain_inr, 125_000.0)
            taxable = max(0.0, gain_inr - 125_000.0)
            base_tax = taxable * 0.125
        else:
            tax_cat = "STCG_EQUITY_20_PCT"
            base_tax = gain_inr * 0.20
    elif kind in {"gold", "silver", "bond"}:
        if holding_months >= 24:
            tax_cat = "LTCG_OTHER_12_5_PCT"
            base_tax = gain_inr * 0.125
        else:
            tax_cat = "STCG_SLAB_RATE"
            base_tax = gain_inr * (income_slab_pct / 100.0)
    else:
        # FD / Debt / Cash interest taxed at income slab rate
        tax_cat = "INCOME_SLAB_RATE"
        base_tax = gain_inr * (income_slab_pct / 100.0)

    cess = base_tax * 0.04  # 4% Health & Education Cess
    total_tax = base_tax + cess
    return {
        "value_type": "ESTIMATED_TAX",
        "asset_type": asset_type,
        "holding_months": holding_months,
        "gain_inr": _r2(gain_inr),
        "exemption_applied_inr": _r2(exemption_used),
        "tax_category": tax_cat,
        "estimated_tax_inr": _r2(base_tax),
        "cess_4_pct_inr": _r2(cess),
        "total_estimated_tax_inr": _r2(total_tax),
        "net_post_tax_gain_inr": _r2(gain_inr - total_tax),
        "disclaimer": "Educational estimate based on simplified Indian capital gains rules. Verify exact applicability with a qualified CA.",
    }


def calculate_risk_metrics(
    periodic_returns_pct: Sequence[float],
    periods_per_year: int = 12,
    risk_free_annual_pct: float = 6.5,
) -> dict[str, Any]:
    """Compute annualized return, volatility, Sharpe ratio, and max drawdown from periodic % returns."""
    if len(periodic_returns_pct) < 2:
        raise ValueError("At least 2 return observations are needed to compute risk metrics.")
    r = np.array(periodic_returns_pct, dtype=float) / 100.0
    mean_p = float(np.mean(r))
    std_p = float(np.std(r, ddof=1))

    annualized_return = ((1.0 + mean_p) ** periods_per_year) - 1.0
    annualized_vol = std_p * np.sqrt(periods_per_year)
    rf = risk_free_annual_pct / 100.0
    sharpe = (annualized_return - rf) / annualized_vol if annualized_vol > 1e-9 else 0.0

    # Cumulative equity curve & max drawdown
    cum = np.cumprod(1.0 + r)
    peaks = np.maximum.accumulate(cum)
    drawdowns = (cum - peaks) / peaks
    max_dd = float(np.min(drawdowns))

    return {
        "value_type": "ACTUAL_STATISTICAL_METRIC",
        "annualized_return_pct": _r2(annualized_return * 100.0),
        "annualized_volatility_pct": _r2(annualized_vol * 100.0),
        "sharpe_ratio": round(float(sharpe), 3),
        "max_drawdown_pct": _r2(abs(max_dd) * 100.0),
        "risk_level": "HIGH" if annualized_vol * 100 > 20 else ("MODERATE" if annualized_vol * 100 > 10 else "LOW"),
    }


def calculate_retirement_projection(
    current_age: int,
    retirement_age: int,
    life_expectancy_age: int,
    monthly_expense_today_inr: float,
    current_retirement_savings_inr: float = 0.0,
    inflation_pct: float = 6.0,
    pre_retirement_return_pct: float = 11.0,
    post_retirement_return_pct: float = 7.5,
) -> dict[str, Any]:
    """Deterministic retirement corpus & required monthly SIP projection."""
    if retirement_age <= current_age or life_expectancy_age <= retirement_age:
        raise ValueError("Retirement age must exceed current age, and life expectancy must exceed retirement age.")

    years_to_retire = retirement_age - current_age
    retirement_years = life_expectancy_age - retirement_age

    annual_expense_at_retirement = (monthly_expense_today_inr * 12.0) * ((1.0 + inflation_pct / 100.0) ** years_to_retire)

    # Real post-retirement return
    real_r = ((1.0 + post_retirement_return_pct / 100.0) / (1.0 + inflation_pct / 100.0)) - 1.0
    if abs(real_r) < 1e-9:
        corpus_required = annual_expense_at_retirement * retirement_years
    else:
        corpus_required = annual_expense_at_retirement * ((1.0 - (1.0 + real_r) ** (-retirement_years)) / real_r) * (1.0 + real_r)

    fv_existing = current_retirement_savings_inr * ((1.0 + pre_retirement_return_pct / 100.0) ** years_to_retire)
    shortfall = max(0.0, corpus_required - fv_existing)

    months = years_to_retire * 12
    mr = (pre_retirement_return_pct / 100.0) / 12.0
    if shortfall <= 0:
        req_sip = 0.0
    elif abs(mr) < 1e-12:
        req_sip = shortfall / months
    else:
        req_sip = shortfall / ((((1.0 + mr) ** months - 1.0) / mr) * (1.0 + mr))

    return {
        "value_type": "ESTIMATED_PROJECTION",
        "years_to_retire": years_to_retire,
        "retirement_duration_years": retirement_years,
        "monthly_expense_at_retirement_inr": _r2(annual_expense_at_retirement / 12.0),
        "target_retirement_corpus_inr": _r2(corpus_required),
        "existing_savings_future_value_inr": _r2(fv_existing),
        "corpus_shortfall_inr": _r2(shortfall),
        "required_monthly_sip_inr": _r2(req_sip),
    }


def calculate_goal_plan(
    target_amount_today_inr: float,
    years: int,
    current_saved_inr: float = 0.0,
    expected_return_pct: float = 11.0,
    inflation_pct: float = 6.0,
) -> dict[str, Any]:
    """Calculate inflation-adjusted goal target and monthly SIP needed."""
    if target_amount_today_inr <= 0 or years <= 0:
        raise ValueError("Target amount and years must be positive.")

    inflation_adjusted_target = target_amount_today_inr * ((1.0 + inflation_pct / 100.0) ** years)
    fv_saved = current_saved_inr * ((1.0 + expected_return_pct / 100.0) ** years)
    gap = max(0.0, inflation_adjusted_target - fv_saved)

    months = years * 12
    mr = (expected_return_pct / 100.0) / 12.0
    if gap <= 0:
        monthly_sip_needed = 0.0
    elif abs(mr) < 1e-12:
        monthly_sip_needed = gap / months
    else:
        monthly_sip_needed = gap / ((((1.0 + mr) ** months - 1.0) / mr) * (1.0 + mr))

    return {
        "value_type": "ESTIMATED_PROJECTION",
        "target_today_inr": _r2(target_amount_today_inr),
        "inflation_adjusted_target_inr": _r2(inflation_adjusted_target),
        "future_value_of_current_savings_inr": _r2(fv_saved),
        "remaining_gap_inr": _r2(gap),
        "required_monthly_sip_inr": _r2(monthly_sip_needed),
    }


def check_emergency_fund(
    monthly_expenses_inr: float,
    monthly_emi_inr: float,
    current_emergency_fund_inr: float,
    recommended_months: int = 6,
) -> dict[str, Any]:
    """Check whether owner has adequate emergency buffer (typically 6 months of expenses + EMIs)."""
    essential_monthly = max(0.0, monthly_expenses_inr) + max(0.0, monthly_emi_inr)
    recommended_corpus = essential_monthly * recommended_months
    months_covered = (current_emergency_fund_inr / essential_monthly) if essential_monthly > 0 else 0.0
    shortfall = max(0.0, recommended_corpus - current_emergency_fund_inr)
    status_label = "ADEQUATE" if months_covered >= recommended_months else ("PARTIAL" if months_covered >= 3 else "CRITICAL_SHORTFALL")
    return {
        "value_type": "ACTUAL_ASSESSMENT",
        "essential_monthly_outflow_inr": _r2(essential_monthly),
        "recommended_emergency_fund_inr": _r2(recommended_corpus),
        "current_emergency_fund_inr": _r2(current_emergency_fund_inr),
        "months_covered": round(months_covered, 1),
        "shortfall_inr": _r2(shortfall),
        "status": status_label,
    }


def run_historical_backtest(
    monthly_sip_inr: float,
    annual_returns_pct: Sequence[float],
    benchmark_name: str = "Historical Equity Index Reference",
) -> dict[str, Any]:
    """Simulate year-by-year SIP & Lump Sum performance over an actual historical return sequence."""
    if monthly_sip_inr <= 0 or not annual_returns_pct:
        raise ValueError("Monthly SIP must be positive and annual returns list cannot be empty.")

    sip_val = 0.0
    total_sip_invested = 0.0
    lump_sum_principal = monthly_sip_inr * 12.0 * len(annual_returns_pct)
    lump_sum_val = lump_sum_principal
    timeline = []

    for idx, ann_ret in enumerate(annual_returns_pct, start=1):
        r = ann_ret / 100.0
        # Approximate monthly compounding for the year
        m_r = (1.0 + r) ** (1.0 / 12.0) - 1.0 if r > -0.99 else -0.2
        for _ in range(12):
            sip_val = (sip_val + monthly_sip_inr) * (1.0 + m_r)
            total_sip_invested += monthly_sip_inr
        lump_sum_val = lump_sum_val * (1.0 + r)
        timeline.append(
            {
                "year_index": idx,
                "annual_return_pct": _r2(ann_ret),
                "sip_invested_inr": _r2(total_sip_invested),
                "sip_value_inr": _r2(sip_val),
                "lump_sum_value_inr": _r2(lump_sum_val),
            }
        )

    return {
        "value_type": "HISTORICAL_SIMULATION",
        "benchmark_name": benchmark_name,
        "years_simulated": len(annual_returns_pct),
        "sip_total_invested_inr": _r2(total_sip_invested),
        "sip_ending_value_inr": _r2(sip_val),
        "lump_sum_invested_inr": _r2(lump_sum_principal),
        "lump_sum_ending_value_inr": _r2(lump_sum_val),
        "timeline": timeline,
    }


def calculate_sip_scenarios(
    monthly_investment_inr: float,
    years: int,
    base_return_pct: float = 12.0,
    inflation_pct: float = 6.0,
    goal_target_inr: float | None = None,
) -> dict[str, Any]:
    """Module 4: Multi-scenario deterministic SIP analysis including bear-market loss stress & post-tax estimate."""
    if monthly_investment_inr <= 0 or years <= 0:
        raise ValueError("Monthly investment and years must be positive.")

    total_invested = monthly_investment_inr * years * 12
    scenarios = []
    for label, rate in [
        ("Bear / Stress Scenario (Market Slowdown)", max(2.0, base_return_pct - 6.0)),
        ("Conservative Scenario", max(4.0, base_return_pct - 3.0)),
        ("Base Assumption Scenario", base_return_pct),
        ("Optimistic Scenario", min(18.0, base_return_pct + 3.0)),
    ]:
        sim = calculate_sip(monthly_investment_inr, rate, years, inflation_pct=inflation_pct)
        gain = max(0.0, sim["projected_future_value_inr"] - total_invested)
        tax = estimate_indian_tax("equity_mf", gain, holding_months=years * 12)
        post_tax_val = total_invested + tax["net_post_tax_gain_inr"]
        scenarios.append(
            {
                "scenario": label,
                "assumed_annual_return_pct": _r2(rate),
                "total_invested_inr": _r2(total_invested),
                "estimated_gross_value_inr": sim["projected_future_value_inr"],
                "estimated_tax_inr": tax["total_estimated_tax_inr"],
                "estimated_post_tax_value_inr": _r2(post_tax_val),
                "inflation_adjusted_real_value_inr": sim["inflation_adjusted_value_inr"],
                "goal_achieved": (post_tax_val >= goal_target_inr) if goal_target_inr else None,
            }
        )

    # Possible temporary loss example (e.g., 20% market correction in Year 2)
    interim_invested = monthly_investment_inr * min(24, years * 12)
    possible_20pct_drawdown_loss = _r2(interim_invested * 0.20)

    return {
        "value_type": "ESTIMATED_MULTI_SCENARIO",
        "monthly_investment_inr": _r2(monthly_investment_inr),
        "years": years,
        "inflation_pct": _r2(inflation_pct),
        "goal_target_inr": _r2(goal_target_inr) if goal_target_inr else None,
        "scenarios": scenarios,
        "possible_loss_awareness": {
            "estimated_interim_20pct_drop_on_2y_corpus_inr": possible_20pct_drawdown_loss,
            "explanation": "Equity mutual funds do not give fixed returns. During a 20% market crash, a 2-year SIP corpus can temporarily show a paper loss before recovering over longer horizons.",
        },
        "disclaimer": "All projections are mathematical illustrations, NOT guaranteed returns.",
    }
