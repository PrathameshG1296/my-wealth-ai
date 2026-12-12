"""Module 5: Investment Opportunity Scanner.

Screens persisted verified company and mutual fund snapshots for financial health,
attractive valuations, consistent cash flow, suitable mutual funds, diversification
opportunities, and emerging financial risks. Never ranks simply by rising price.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.models import (
    CompanyFinancialSnapshot,
    MutualFundResearchRecord,
    OpportunityScanResult,
    PortfolioHolding,
)
from app.research.stock_engine import (
    CLASSIFICATION_AVOID,
    CLASSIFICATION_HIGH_RISK,
    CLASSIFICATION_STRONG_ATTRACTIVE,
)


def run_opportunity_scan(db: Session, owner_id: str) -> dict[str, Any]:
    """Screen all verified database records for opportunities & risks."""
    companies = db.query(CompanyFinancialSnapshot).all()
    funds = db.query(MutualFundResearchRecord).all()
    holdings = db.query(PortfolioHolding).filter(PortfolioHolding.owner_id == owner_id).all()

    owned_sectors = {str(h.sector_or_scheme_type or "").lower() for h in holdings}
    owned_categories = {str(h.asset_category or "").lower() for h in holdings}

    healthy_companies = []
    attractive_valuations = []
    improving_businesses = []
    consistent_cashflow = []
    emerging_risks = []
    diversification_opps = []

    for c in companies:
        try:
            payload = json.loads(c.payload_json)
        except Exception:
            payload = {}
        f = payload.get("fundamentals") or {}
        val = payload.get("valuation_analysis") or {}
        ocf = f.get("operating_cashflow_inr")
        pos_ocf_yrs = f.get("positive_ocf_years") or 0

        item_summary = {
            "symbol": c.symbol,
            "company_name": c.company_name,
            "sector": c.sector,
            "price_inr": c.current_price_inr,
            "pe_ratio": c.pe_ratio,
            "roe_pct": c.roe_pct,
            "debt_to_equity": c.debt_to_equity,
            "revenue_growth_pct": c.revenue_growth_pct,
            "net_profit_growth_pct": c.net_profit_growth_pct,
            "classification": c.classification,
            "data_date": c.data_date,
            "source_url": c.source_url,
        }

        if (c.roe_pct or 0) >= 15.0 and (c.debt_to_equity is None or c.debt_to_equity <= 0.5) and (ocf is None or ocf > 0):
            healthy_companies.append({
                **item_summary,
                "reason": f"ROE {c.roe_pct}% with low Debt/Equity ({c.debt_to_equity}) and positive cash generation.",
            })

        if c.classification == CLASSIFICATION_STRONG_ATTRACTIVE or (
            (c.pe_ratio is not None and 0 < c.pe_ratio <= 25.0) and (val.get("margin_of_safety_pct") or 0) >= 0
        ):
            attractive_valuations.append({
                **item_summary,
                "intrinsic_estimate_inr": val.get("intrinsic_value_estimate_inr"),
                "reason": f"P/E {c.pe_ratio}x with conservative intrinsic value estimate ₹{val.get('intrinsic_value_estimate_inr')}.",
            })

        if (c.revenue_growth_pct or 0) >= 10.0 and (c.net_profit_growth_pct or 0) >= 10.0:
            improving_businesses.append({
                **item_summary,
                "reason": f"Revenue growing {c.revenue_growth_pct}% alongside profit growth {c.net_profit_growth_pct}%.",
            })

        if pos_ocf_yrs >= 2 or (c.free_cashflow_inr and c.free_cashflow_inr > 0):
            consistent_cashflow.append({
                **item_summary,
                "free_cashflow_inr": c.free_cashflow_inr,
                "reason": f"Positive operating cash flow in {pos_ocf_yrs} audited period(s) and FCF ₹{c.free_cashflow_inr or 0:,.0f}.",
            })

        if c.classification in {CLASSIFICATION_HIGH_RISK, CLASSIFICATION_AVOID} or (c.debt_to_equity and c.debt_to_equity > 1.5) or (ocf is not None and ocf < 0):
            emerging_risks.append({
                **item_summary,
                "red_flags": payload.get("red_flags") or payload.get("opposing_evidence") or [],
                "reason": f"Flagged under {c.classification}: check leverage, negative cash flow, or valuation risk.",
            })

        if c.sector and c.sector.lower() not in owned_sectors and c.classification == CLASSIFICATION_STRONG_ATTRACTIVE:
            diversification_opps.append({
                **item_summary,
                "reason": f"Sector '{c.sector}' is currently underrepresented in your recorded portfolio.",
            })

    suitable_funds = []
    for mf in funds:
        if mf.plan_type == "Direct" and mf.option_type == "Growth":
            if (mf.sharpe_ratio is None or mf.sharpe_ratio >= 0.4):
                suitable_funds.append({
                    "scheme_code": mf.scheme_code,
                    "scheme_name": mf.scheme_name,
                    "amc": mf.amc,
                    "category": mf.category,
                    "nav_inr": mf.nav_inr,
                    "nav_date": mf.nav_date,
                    "cagr_3y_pct": mf.cagr_3y_pct,
                    "cagr_5y_pct": mf.cagr_5y_pct,
                    "sharpe_ratio": mf.sharpe_ratio,
                    "max_drawdown_pct": mf.max_drawdown_pct,
                    "reason": f"Direct Growth plan with Sharpe Ratio {mf.sharpe_ratio} and Max Drawdown {mf.max_drawdown_pct}%.",
                    "source_url": mf.source_url,
                })

    if "gold" not in owned_categories:
        diversification_opps.append({
            "symbol": "GOLD_ALLOCATION_NOTE",
            "company_name": "Gold / Sovereign Gold Bond / Gold ETF Diversification",
            "sector": "Precious Metals Hedge",
            "reason": "You currently have 0% recorded Gold exposure; a modest 5–10% gold hedge can reduce equity drawdown.",
        })

    result = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "scanned_companies_count": len(companies),
        "scanned_funds_count": len(funds),
        "methodology_note": "Ranked strictly on financial health, cash flow, valuation margin, and risk-adjusted mutual fund quality — never on rising price momentum alone.",
        "shortlists": {
            "financially_healthy_companies": healthy_companies[:10],
            "attractive_valuations": attractive_valuations[:10],
            "improving_businesses": improving_businesses[:10],
            "consistent_cash_flow": consistent_cashflow[:10],
            "suitable_mutual_funds": suitable_funds[:10],
            "diversification_opportunities": diversification_opps[:10],
            "emerging_financial_risks": emerging_risks[:10],
        },
        "data_notice": (
            "No verified company or mutual fund snapshots are cached yet. Search/analyze companies or mutual funds first (or sync official feeds) to populate live scanner results."
            if (len(companies) == 0 and len(funds) == 0)
            else None
        ),
    }

    db.add(OpportunityScanResult(scan_type="COMPANY_AND_FUND_SCREEN", summary_json=json.dumps(result)))
    db.commit()
    return result
