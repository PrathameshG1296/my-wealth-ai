"""Module 3: Mutual Fund Research Engine backed by official AMFI + MFapi.in historical NAV data.

Rules:
- Computes 1Y, 3Y, 5Y, 10Y CAGR, Rolling Returns, Std Dev, Sharpe Ratio, and Max Drawdown from real NAV history.
- Never selects a fund solely on past returns.
- Reports DATA UNAVAILABLE for factsheet-only fields not present in AMFI feeds.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

import numpy as np
from sqlalchemy.orm import Session

from app.data.sources import _infer_mf_plan_and_option, fetch_mfapi_scheme_history
from app.models import MutualFundResearchRecord


def _r2(v: Optional[float]) -> Optional[float]:
    return round(float(v), 2) if v is not None else None


def _parse_nav_history(raw_rows: list[dict[str, Any]]) -> list[tuple[datetime, float]]:
    parsed: list[tuple[datetime, float]] = []
    for row in raw_rows:
        dt_s = row.get("date")
        nav_s = row.get("nav")
        if not dt_s or not nav_s:
            continue
        try:
            dt = datetime.strptime(dt_s.strip(), "%d-%m-%Y").replace(tzinfo=timezone.utc)
            nav = float(nav_s)
            if nav > 0:
                parsed.append((dt, nav))
        except Exception:
            continue
    parsed.sort(key=lambda x: x[0])
    return parsed


def _cagr_over_years(series: list[tuple[datetime, float]], years: int) -> Optional[float]:
    if len(series) < 2:
        return None
    end_dt, end_nav = series[-1]
    target_dt = end_dt - timedelta(days=int(years * 365.25))
    # Find closest NAV on or before target_dt (within 45 days tolerance)
    candidates = [item for item in series if item[0] <= target_dt + timedelta(days=15)]
    if not candidates:
        return None
    start_dt, start_nav = min(candidates, key=lambda item: abs((item[0] - target_dt).days))
    if abs((start_dt - target_dt).days) > 60 or start_nav <= 0:
        return None
    actual_years = max(0.5, (end_dt - start_dt).days / 365.25)
    cagr = ((end_nav / start_nav) ** (1.0 / actual_years)) - 1.0
    return _r2(cagr * 100.0)


def _compute_monthly_risk_stats(series: list[tuple[datetime, float]]) -> dict[str, Any]:
    """Sample month-end NAVs over up to 5 years to compute volatility, Sharpe, max drawdown, and 3Y rolling returns."""
    if len(series) < 30:
        return {"std_dev_pct": None, "sharpe_ratio": None, "max_drawdown_pct": None, "rolling_3y": None}

    # Month-end sampling
    monthly: dict[tuple[int, int], tuple[datetime, float]] = {}
    for dt, nav in series:
        monthly[(dt.year, dt.month)] = (dt, nav)
    m_list = [monthly[k] for k in sorted(monthly.keys())]
    if len(m_list) < 12:
        return {"std_dev_pct": None, "sharpe_ratio": None, "max_drawdown_pct": None, "rolling_3y": None}

    navs = np.array([v for _, v in m_list], dtype=float)
    # Use trailing 60 months for risk metrics if available
    recent_navs = navs[-61:] if len(navs) > 61 else navs
    rets = np.diff(recent_navs) / recent_navs[:-1]
    ann_return = ((1.0 + float(np.mean(rets))) ** 12) - 1.0
    std_dev = float(np.std(rets, ddof=1) * np.sqrt(12)) if len(rets) > 1 else 0.0
    sharpe = (ann_return - 0.065) / std_dev if std_dev > 1e-6 else None

    peaks = np.maximum.accumulate(recent_navs)
    max_dd = float(abs(np.min((recent_navs - peaks) / peaks)) * 100.0)

    # 3Y (36-month) rolling CAGR if >= 40 monthly points
    rolling_3y = None
    if len(navs) >= 40:
        r3_vals = [(((navs[i] / navs[i - 36]) ** (1.0 / 3.0)) - 1.0) * 100.0 for i in range(36, len(navs)) if navs[i - 36] > 0]
        if r3_vals:
            rolling_3y = {
                "mean_cagr_pct": _r2(float(np.mean(r3_vals))),
                "min_cagr_pct": _r2(float(np.min(r3_vals))),
                "max_cagr_pct": _r2(float(np.max(r3_vals))),
                "observations": len(r3_vals),
            }

    return {
        "std_dev_pct": _r2(std_dev * 100.0),
        "sharpe_ratio": round(float(sharpe), 3) if sharpe is not None else None,
        "max_drawdown_pct": _r2(max_dd),
        "rolling_3y": rolling_3y,
    }


def _infer_riskometer(category: str, std_dev_pct: Optional[float]) -> str:
    cat = (category or "").lower()
    if "liquid" in cat or "overnight" in cat:
        return "Low to Moderate"
    if "debt" in cat or "gilt" in cat or "bond" in cat:
        return "Moderate"
    if "hybrid" in cat or "balanced" in cat:
        return "High"
    if std_dev_pct is not None and std_dev_pct < 8.0:
        return "Moderate"
    return "Very High (Equity / Market-Linked)"


def analyze_mf_scheme_payload(raw_data: dict[str, Any]) -> dict[str, Any]:
    """Deterministically evaluate a mutual fund from AMFI/MFapi historical NAV data."""
    now_iso = datetime.now(timezone.utc).isoformat()
    if raw_data.get("verification_status") == "DATA_UNAVAILABLE":
        return {
            "scheme_code": raw_data.get("scheme_code"),
            "verification_status": "DATA_UNAVAILABLE",
            "source_url": raw_data.get("source_url"),
            "retrieval_timestamp": now_iso,
            "error": raw_data.get("error", "DATA UNAVAILABLE"),
        }

    scheme_name = raw_data.get("scheme_name", "")
    plan_type, option_type = _infer_mf_plan_and_option(scheme_name)
    series = _parse_nav_history(raw_data.get("nav_history") or [])
    if not series:
        return {
            "scheme_code": raw_data.get("scheme_code"),
            "scheme_name": scheme_name,
            "verification_status": "DATA_UNAVAILABLE",
            "source_url": raw_data.get("source_url"),
            "retrieval_timestamp": now_iso,
            "error": "DATA UNAVAILABLE: No valid historical NAV points found.",
        }

    latest_dt, latest_nav = series[-1]
    cagr_1y = _cagr_over_years(series, 1)
    cagr_3y = _cagr_over_years(series, 3)
    cagr_5y = _cagr_over_years(series, 5)
    cagr_10y = _cagr_over_years(series, 10)
    risk_stats = _compute_monthly_risk_stats(series)
    category = raw_data.get("category") or "DATA UNAVAILABLE"
    riskometer = _infer_riskometer(category, risk_stats.get("std_dev_pct"))

    supporting: list[str] = []
    opposing: list[str] = []

    if plan_type == "Direct":
        supporting.append("Direct Plan avoids distributor trail commission, preserving compounding.")
    elif plan_type == "Regular":
        opposing.append("Regular Plan deducts ongoing distributor commission; a Direct Plan variant is cheaper.")

    if option_type == "IDCW":
        opposing.append("IDCW (Dividend) option interrupts compounding and is taxed at slab rate; Growth option is generally better for wealth building.")

    sharpe = risk_stats.get("sharpe_ratio")
    if sharpe is not None:
        if sharpe >= 0.7:
            supporting.append(f"Strong risk-adjusted return (Sharpe Ratio = {sharpe}).")
        elif sharpe < 0.3:
            opposing.append(f"Weak risk-adjusted performance (Sharpe Ratio = {sharpe}).")

    max_dd = risk_stats.get("max_drawdown_pct")
    if max_dd is not None and max_dd > 30.0:
        opposing.append(f"Experienced deep historical drop (Max Drawdown = {max_dd}%). Requires >= 5–7 year horizon.")

    if cagr_5y is None:
        opposing.append("Less than 5 years of verified NAV history available; long-term cycle durability unverified.")

    return {
        "scheme_code": raw_data["scheme_code"],
        "scheme_name": scheme_name,
        "amc": raw_data.get("amc") or "DATA UNAVAILABLE",
        "plan_type": plan_type,
        "option_type": option_type,
        "category": category,
        "benchmark": "DATA UNAVAILABLE (Check Scheme Information Document / AMC Factsheet)",
        "nav_inr": round(latest_nav, 4),
        "nav_date": latest_dt.strftime("%Y-%m-%d"),
        "returns": {
            "cagr_1y_pct": cagr_1y,
            "cagr_3y_pct": cagr_3y,
            "cagr_5y_pct": cagr_5y,
            "cagr_10y_pct": cagr_10y,
            "rolling_3y": risk_stats.get("rolling_3y"),
        },
        "risk_metrics": {
            "riskometer": riskometer,
            "std_dev_pct": risk_stats.get("std_dev_pct"),
            "sharpe_ratio": sharpe,
            "max_drawdown_pct": max_dd,
        },
        "factsheet_disclosures": {
            "expense_ratio_pct": "DATA UNAVAILABLE (Check AMC Monthly Factsheet)",
            "exit_load": "DATA UNAVAILABLE (Check AMC Scheme Information Document)",
            "portfolio_holdings": "DATA UNAVAILABLE (Check AMC Monthly Portfolio Disclosure)",
            "sector_allocation": "DATA UNAVAILABLE (Check AMC Monthly Factsheet)",
            "top_holdings_concentration": "DATA UNAVAILABLE",
            "fund_manager_history": "DATA UNAVAILABLE",
            "aum_and_liquidity": "DATA UNAVAILABLE",
        },
        "supporting_evidence": supporting,
        "opposing_evidence": opposing,
        "selection_warning": "Never choose a mutual fund solely on past trailing returns; check plan type (Direct), risk-adjusted Sharpe, drawdown, and goal horizon.",
        "provenance": {
            "source_url": raw_data.get("source_url"),
            "publication_date": latest_dt.strftime("%Y-%m-%d"),
            "data_date": latest_dt.strftime("%Y-%m-%d"),
            "retrieval_timestamp": now_iso,
            "verification_status": raw_data.get("verification_status"),
        },
    }


async def research_and_persist_mutual_fund(db: Session, scheme_code: str) -> dict[str, Any]:
    """Fetch verified MFapi/AMFI history, analyze metrics, and store in MutualFundResearchRecord."""
    raw = await fetch_mfapi_scheme_history(scheme_code)
    analysis = analyze_mf_scheme_payload(raw)
    if analysis.get("verification_status") == "DATA_UNAVAILABLE":
        return analysis

    ret = analysis["returns"]
    risk = analysis["risk_metrics"]
    prov = analysis["provenance"]
    rec = db.query(MutualFundResearchRecord).filter(MutualFundResearchRecord.scheme_code == analysis["scheme_code"]).first()
    if rec is None:
        rec = MutualFundResearchRecord(
            scheme_code=analysis["scheme_code"],
            scheme_name=analysis["scheme_name"],
            amc=str(analysis.get("amc")),
            plan_type=analysis["plan_type"],
            option_type=analysis["option_type"],
            category=str(analysis.get("category")),
            nav_inr=analysis.get("nav_inr"),
            nav_date=analysis.get("nav_date"),
            cagr_1y_pct=ret.get("cagr_1y_pct"),
            cagr_3y_pct=ret.get("cagr_3y_pct"),
            cagr_5y_pct=ret.get("cagr_5y_pct"),
            cagr_10y_pct=ret.get("cagr_10y_pct"),
            std_dev_pct=risk.get("std_dev_pct"),
            sharpe_ratio=risk.get("sharpe_ratio"),
            max_drawdown_pct=risk.get("max_drawdown_pct"),
            payload_json=json.dumps(analysis),
            source_url=str(prov.get("source_url")),
            verification_status=str(prov.get("verification_status")),
        )
        db.add(rec)
    else:
        rec.scheme_name = analysis["scheme_name"]
        rec.nav_inr = analysis.get("nav_inr")
        rec.nav_date = analysis.get("nav_date")
        rec.cagr_1y_pct = ret.get("cagr_1y_pct")
        rec.cagr_3y_pct = ret.get("cagr_3y_pct")
        rec.cagr_5y_pct = ret.get("cagr_5y_pct")
        rec.cagr_10y_pct = ret.get("cagr_10y_pct")
        rec.std_dev_pct = risk.get("std_dev_pct")
        rec.sharpe_ratio = risk.get("sharpe_ratio")
        rec.max_drawdown_pct = risk.get("max_drawdown_pct")
        rec.payload_json = json.dumps(analysis)
        rec.retrieved_at = datetime.now(timezone.utc)
    db.commit()
    return analysis


def compare_mutual_funds(funds: list[dict[str, Any]]) -> dict[str, Any]:
    """Fairly compare multiple analyzed mutual funds using risk-adjusted quality, never just past returns."""
    valid = [f for f in funds if f.get("verification_status") != "DATA_UNAVAILABLE"]
    if not valid:
        return {"compared": [], "note": "DATA UNAVAILABLE: No verified funds provided for comparison."}

    def _fair_score(f: dict[str, Any]) -> float:
        score = 0.0
        if f.get("plan_type") == "Direct":
            score += 2.0
        if f.get("option_type") == "Growth":
            score += 1.0
        sharpe = (f.get("risk_metrics") or {}).get("sharpe_ratio")
        if sharpe is not None:
            score += sharpe * 2.0
        dd = (f.get("risk_metrics") or {}).get("max_drawdown_pct")
        if dd is not None:
            score -= dd * 0.05
        rolling = (f.get("returns") or {}).get("rolling_3y")
        if rolling and rolling.get("min_cagr_pct") is not None:
            score += rolling["min_cagr_pct"] * 0.1
        return round(score, 2)

    ranked = sorted(
        [
            {
                "scheme_code": f["scheme_code"],
                "scheme_name": f["scheme_name"],
                "category": f.get("category"),
                "plan_type": f.get("plan_type"),
                "option_type": f.get("option_type"),
                "cagr_3y_pct": f["returns"].get("cagr_3y_pct"),
                "cagr_5y_pct": f["returns"].get("cagr_5y_pct"),
                "sharpe_ratio": f["risk_metrics"].get("sharpe_ratio"),
                "max_drawdown_pct": f["risk_metrics"].get("max_drawdown_pct"),
                "risk_adjusted_score": _fair_score(f),
            }
            for f in valid
        ],
        key=lambda x: x["risk_adjusted_score"],
        reverse=True,
    )
    categories = {f.get("category") for f in valid}
    return {
        "compared": ranked,
        "same_category_warning": None if len(categories) <= 1 else "Comparing funds across different SEBI categories is not apples-to-apples; compare within the same category.",
        "methodology": "Ranked by Direct/Growth cost efficiency, Sharpe Ratio, drawdown resilience, and rolling consistency — never by trailing return alone.",
    }
