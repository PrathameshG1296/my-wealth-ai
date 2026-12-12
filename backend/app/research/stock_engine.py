"""Module 1 & 2: Indian Company Research & Deterministic Stock Selection Engine.

Rules:
- Never invent missing financial fields. Unavailable disclosures report 'DATA UNAVAILABLE'.
- Never use DEMO_EDUCATIONAL data in real company/stock research.
- Every classification includes supporting evidence, opposing evidence, and explicit valuation assumptions.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, Optional

import numpy as np
from sqlalchemy.orm import Session

from app.data.sources import (
    _normalize_indian_symbol,
    _raw_val,
    fetch_nse_equity_directory,
    fetch_yahoo_company_bundle,
)
from app.models import CompanyFinancialSnapshot, ListedCompanyRecord

CLASSIFICATION_STRONG_ATTRACTIVE = "Strong business, valuation attractive"
CLASSIFICATION_STRONG_EXPENSIVE = "Strong business, valuation expensive"
CLASSIFICATION_INVESTIGATE = "Business needs further investigation"
CLASSIFICATION_HIGH_RISK = "High risk"
CLASSIFICATION_AVOID = "Avoid based on identified red flags"
CLASSIFICATION_UNAVAILABLE = "DATA UNAVAILABLE"


def _r2(v: Optional[float]) -> Optional[float]:
    return round(float(v), 2) if v is not None else None


async def sync_nse_company_directory(db: Session, force_refresh: bool = False) -> dict[str, Any]:
    """Persist official NSE EQUITY_L.csv companies into ListedCompanyRecord."""
    res = await fetch_nse_equity_directory(force_refresh=force_refresh)
    if res.get("verification_status") == "DATA_UNAVAILABLE":
        existing_count = db.query(ListedCompanyRecord).count()
        return {
            "synced": False,
            "cached_db_count": existing_count,
            "verification_status": "DATA_UNAVAILABLE" if existing_count == 0 else "CACHED_DB_ONLY",
            "source_url": res.get("source_url"),
            "retrieval_timestamp": res.get("retrieval_timestamp"),
            "error": res.get("error"),
        }

    companies = res["companies"]
    existing_map = {r.symbol: r for r in db.query(ListedCompanyRecord).all()}
    now = datetime.now(timezone.utc)
    inserted = 0
    for c in companies:
        rec = existing_map.get(c["symbol"])
        if rec is None:
            db.add(
                ListedCompanyRecord(
                    symbol=c["symbol"],
                    base_symbol=c["base_symbol"],
                    company_name=c["company_name"],
                    exchange=c["exchange"],
                    series=c["series"],
                    isin=c["isin"],
                    listing_date=c["listing_date"],
                    face_value=c["face_value"],
                    source_url=res["source_url"],
                    retrieved_at=now,
                )
            )
            inserted += 1
        else:
            rec.company_name = c["company_name"]
            rec.isin = c["isin"]
            rec.retrieved_at = now
    db.commit()
    return {
        "synced": True,
        "total_listed_companies": len(companies),
        "newly_added": inserted,
        "source_url": res["source_url"],
        "data_date": res["data_date"],
        "retrieval_timestamp": res["retrieval_timestamp"],
        "verification_status": res["verification_status"],
    }


def _compute_price_history_metrics(chart_res: dict[str, Any]) -> dict[str, Any]:
    meta = chart_res.get("meta") or {}
    timestamps = chart_res.get("timestamp") or []
    quote = ((chart_res.get("indicators") or {}).get("quote") or [{}])[0]
    closes_raw = quote.get("close") or []
    volumes_raw = quote.get("volume") or []

    clean_pairs = [
        (ts, float(cl))
        for ts, cl in zip(timestamps, closes_raw)
        if cl is not None and float(cl) > 0
    ]
    current_price = meta.get("regularMarketPrice")
    if current_price is None and clean_pairs:
        current_price = clean_pairs[-1][1]

    if len(clean_pairs) < 2:
        return {
            "current_price_inr": _r2(current_price),
            "price_1y_return_pct": None,
            "price_3y_return_pct": None,
            "price_5y_return_pct": None,
            "annualized_volatility_pct": None,
            "max_drawdown_pct": None,
            "price_percentile_5y": None,
            "avg_monthly_volume": None,
            "history_points": [],
        }

    prices = np.array([p for _, p in clean_pairs], dtype=float)
    returns = np.diff(prices) / prices[:-1]
    vol = float(np.std(returns, ddof=1) * np.sqrt(12) * 100.0) if len(returns) > 1 else None
    peaks = np.maximum.accumulate(prices)
    max_dd = float(abs(np.min((prices - peaks) / peaks)) * 100.0)

    def _ret_back(months: int) -> Optional[float]:
        if len(prices) > months:
            base = prices[-(months + 1)]
            return _r2(((prices[-1] / base) - 1.0) * 100.0) if base > 0 else None
        return None

    min_p, max_p = float(np.min(prices)), float(np.max(prices))
    pct_5y = _r2(((prices[-1] - min_p) / (max_p - min_p) * 100.0)) if max_p > min_p else 50.0
    valid_vols = [float(v) for v in volumes_raw if isinstance(v, (int, float)) and v > 0]

    history_points = [
        {
            "date": datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d"),
            "close_inr": round(cl, 2),
        }
        for ts, cl in clean_pairs[-36:]
    ]

    return {
        "current_price_inr": _r2(current_price),
        "price_1y_return_pct": _ret_back(12),
        "price_3y_return_pct": _ret_back(36),
        "price_5y_return_pct": _ret_back(len(prices) - 1) if len(prices) >= 48 else None,
        "annualized_volatility_pct": _r2(vol),
        "max_drawdown_pct": _r2(max_dd),
        "5y_low_inr": _r2(min_p),
        "5y_high_inr": _r2(max_p),
        "price_percentile_5y": pct_5y,
        "avg_monthly_volume": int(np.mean(valid_vols)) if valid_vols else None,
        "history_points": history_points,
    }


def _extract_statements(summary_res: dict[str, Any]) -> dict[str, Any]:
    inc_stmts = ((summary_res.get("incomeStatementHistory") or {}).get("incomeStatementHistory")) or []
    bal_stmts = ((summary_res.get("balanceSheetHistory") or {}).get("balanceSheetHistory")) or []
    cf_stmts = ((summary_res.get("cashflowStatementHistory") or {}).get("cashflowStatementHistory")) or []

    yearly_history: list[dict[str, Any]] = []
    for idx, inc in enumerate(inc_stmts):
        end_dt = ((inc.get("endDate") or {}).get("fmt")) or f"Year-{idx + 1}"
        rev = _raw_val(inc.get("totalRevenue"))
        ebit = _raw_val(inc.get("ebit")) or _raw_val(inc.get("operatingIncome"))
        net_inc = _raw_val(inc.get("netIncome"))
        op_margin = _r2((ebit / rev) * 100.0) if (ebit is not None and rev and rev > 0) else None

        bal = bal_stmts[idx] if idx < len(bal_stmts) else {}
        tot_assets = _raw_val(bal.get("totalAssets"))
        cur_liab = _raw_val(bal.get("totalCurrentLiabilities"))
        tot_debt = _raw_val(bal.get("longTermDebt"))
        short_debt = _raw_val(bal.get("shortLongTermDebt"))
        debt_sum = (tot_debt or 0.0) + (short_debt or 0.0) if (tot_debt is not None or short_debt is not None) else None
        equity = _raw_val(bal.get("totalStockholderEquity"))

        cf = cf_stmts[idx] if idx < len(cf_stmts) else {}
        ocf = _raw_val(cf.get("totalCashFromOperatingActivities"))
        capex = _raw_val(cf.get("capitalExpenditures"))
        fcf = (ocf + capex) if (ocf is not None and capex is not None and capex < 0) else (
            (ocf - capex) if (ocf is not None and capex is not None) else None
        )

        roce = None
        if ebit is not None and tot_assets is not None and cur_liab is not None and (tot_assets - cur_liab) > 0:
            roce = _r2((ebit / (tot_assets - cur_liab)) * 100.0)

        yearly_history.append(
            {
                "fiscal_period_end": end_dt,
                "revenue_inr": rev,
                "operating_income_ebit_inr": ebit,
                "net_profit_inr": net_inc,
                "operating_margin_pct": op_margin,
                "total_debt_inr": debt_sum,
                "shareholder_equity_inr": equity,
                "operating_cashflow_inr": ocf,
                "free_cashflow_inr": fcf,
                "roce_pct": roce,
            }
        )

    # Compute multi-year revenue & net profit CAGR if >= 2 years
    rev_cagr = None
    pat_cagr = None
    if len(yearly_history) >= 2:
        newest = yearly_history[0]
        oldest = yearly_history[-1]
        yrs = max(1, len(yearly_history) - 1)
        if newest.get("revenue_inr") and oldest.get("revenue_inr") and oldest["revenue_inr"] > 0 and newest["revenue_inr"] > 0:
            rev_cagr = _r2((((newest["revenue_inr"] / oldest["revenue_inr"]) ** (1.0 / yrs)) - 1.0) * 100.0)
        if newest.get("net_profit_inr") and oldest.get("net_profit_inr") and oldest["net_profit_inr"] > 0 and newest["net_profit_inr"] > 0:
            pat_cagr = _r2((((newest["net_profit_inr"] / oldest["net_profit_inr"]) ** (1.0 / yrs)) - 1.0) * 100.0)

    positive_ocf_years = sum(1 for y in yearly_history if (y.get("operating_cashflow_inr") or 0) > 0)
    return {
        "yearly_history": yearly_history,
        "multi_year_revenue_cagr_pct": rev_cagr,
        "multi_year_profit_cagr_pct": pat_cagr,
        "positive_ocf_years": positive_ocf_years,
        "years_count": len(yearly_history),
    }


def analyze_company_bundle(
    symbol: str,
    bundle: dict[str, Any],
    listed_record: Optional[ListedCompanyRecord] = None,
) -> dict[str, Any]:
    """Deterministically analyze company quality, valuation, downside scenarios, and classification."""
    norm = _normalize_indian_symbol(symbol)
    now_iso = datetime.now(timezone.utc).isoformat()

    if bundle.get("verification_status") == "DATA_UNAVAILABLE":
        return {
            "symbol": norm,
            "company_name": listed_record.company_name if listed_record else norm,
            "exchange": listed_record.exchange if listed_record else "NSE",
            "isin": listed_record.isin if listed_record else "DATA UNAVAILABLE",
            "verification_status": "DATA_UNAVAILABLE",
            "classification": CLASSIFICATION_UNAVAILABLE,
            "source_url": bundle.get("source_url", ""),
            "data_date": None,
            "retrieval_timestamp": now_iso,
            "error": bundle.get("error", "DATA UNAVAILABLE"),
            "supporting_evidence": [],
            "opposing_evidence": ["Verified live company financial data could not be retrieved."],
        }

    chart_res = bundle.get("chart_result") or {}
    summary_res = bundle.get("summary_result") or {}
    chart_meta = chart_res.get("meta") or {}
    profile = summary_res.get("assetProfile") or {}
    fin_data = summary_res.get("financialData") or {}
    key_stats = summary_res.get("defaultKeyStatistics") or {}
    sum_detail = summary_res.get("summaryDetail") or {}
    holders = summary_res.get("majorHoldersBreakdown") or {}

    price_metrics = _compute_price_history_metrics(chart_res)
    stmt_metrics = _extract_statements(summary_res)

    price = _raw_val(fin_data.get("currentPrice")) or price_metrics.get("current_price_inr")
    eps = _raw_val(key_stats.get("trailingEps"))
    pe_ratio = _raw_val(sum_detail.get("trailingPE")) or (
        _r2(price / eps) if (price and eps and eps > 0) else None
    )
    pb_ratio = _raw_val(key_stats.get("priceToBook"))
    roe_raw = _raw_val(fin_data.get("returnOnEquity"))
    roe_pct = _r2(roe_raw * 100.0) if roe_raw is not None else None

    dte_raw = _raw_val(fin_data.get("debtToEquity"))
    # Yahoo returns debtToEquity in percentage points (e.g., 8.5 means 0.085 ratio)
    debt_to_equity = _r2(dte_raw / 100.0) if dte_raw is not None else None

    op_margin_raw = _raw_val(fin_data.get("operatingMargins"))
    operating_margin_pct = _r2(op_margin_raw * 100.0) if op_margin_raw is not None else (
        stmt_metrics["yearly_history"][0].get("operating_margin_pct") if stmt_metrics["yearly_history"] else None
    )
    rev_growth_raw = _raw_val(fin_data.get("revenueGrowth"))
    revenue_growth_pct = _r2(rev_growth_raw * 100.0) if rev_growth_raw is not None else stmt_metrics.get("multi_year_revenue_cagr_pct")
    pat_growth_raw = _raw_val(fin_data.get("earningsGrowth"))
    profit_growth_pct = _r2(pat_growth_raw * 100.0) if pat_growth_raw is not None else stmt_metrics.get("multi_year_profit_cagr_pct")

    fcf_inr = _raw_val(fin_data.get("freeCashflow")) or (
        stmt_metrics["yearly_history"][0].get("free_cashflow_inr") if stmt_metrics["yearly_history"] else None
    )
    ocf_inr = _raw_val(fin_data.get("operatingCashflow")) or (
        stmt_metrics["yearly_history"][0].get("operating_cashflow_inr") if stmt_metrics["yearly_history"] else None
    )
    roce_pct = stmt_metrics["yearly_history"][0].get("roce_pct") if stmt_metrics["yearly_history"] else None

    insider_raw = _raw_val(holders.get("insidersPercentHeld")) or _raw_val(key_stats.get("heldPercentInsiders"))
    inst_raw = _raw_val(holders.get("institutionsPercentHeld")) or _raw_val(key_stats.get("heldPercentInstitutions"))
    promoter_holding_pct = _r2(insider_raw * 100.0) if insider_raw is not None else None
    institutional_holding_pct = _r2(inst_raw * 100.0) if inst_raw is not None else None

    # Conservative Intrinsic Value Estimate (Graham-adjusted Earnings Power with explicit assumptions)
    intrinsic_est = None
    margin_of_safety_pct = None
    downside_scenarios = []
    if eps and eps > 0:
        conservative_g = min(max((profit_growth_pct or 8.0), 4.0), 14.0)
        # Graham-style conservative fair P/E cap = min(22, 8.5 + 1.1 * g) adjusted for 10Y G-Sec yield (~6.85%)
        fair_pe = min(24.0, (8.5 + 1.1 * conservative_g) * (4.4 / 6.85) * 1.35)
        intrinsic_est = _r2(eps * fair_pe)
        if price and intrinsic_est > 0:
            margin_of_safety_pct = _r2(((intrinsic_est - price) / intrinsic_est) * 100.0)
        downside_scenarios = [
            {
                "scenario": "Earnings Slowdown (-20% EPS) & P/E Compression (15x)",
                "stressed_price_inr": _r2((eps * 0.8) * 15.0),
                "implied_downside_pct": _r2((((eps * 0.8 * 15.0) - price) / price) * 100.0) if price else None,
            },
            {
                "scenario": "Severe Bear Market Compression (12x Trailing EPS)",
                "stressed_price_inr": _r2(eps * 12.0),
                "implied_downside_pct": _r2((((eps * 12.0) - price) / price) * 100.0) if price else None,
            },
        ]

    # Deterministic Business Quality & Valuation Scoring
    supporting: list[str] = []
    opposing: list[str] = []
    red_flags: list[str] = []

    quality_pts = 0
    if roe_pct is not None:
        if roe_pct >= 15.0:
            quality_pts += 2
            supporting.append(f"Healthy ROE of {roe_pct}% (>= 15% capital efficiency benchmark).")
        elif roe_pct < 8.0:
            opposing.append(f"Low ROE of {roe_pct}% indicates weak return on shareholder capital.")
    if debt_to_equity is not None:
        if debt_to_equity <= 0.5:
            quality_pts += 2
            supporting.append(f"Conservative debt-to-equity ratio of {debt_to_equity}.")
        elif debt_to_equity > 1.5:
            red_flags.append(f"High financial leverage: Debt-to-Equity = {debt_to_equity} (> 1.5).")
            opposing.append(f"Elevated debt burden (D/E {debt_to_equity}) increases interest/downturn risk.")
    if operating_margin_pct is not None:
        if operating_margin_pct >= 15.0:
            quality_pts += 1
            supporting.append(f"Solid operating margin of {operating_margin_pct}%.")
        elif operating_margin_pct < 5.0:
            opposing.append(f"Thin operating margin ({operating_margin_pct}%) leaves little buffer in slowdowns.")
    if ocf_inr is not None:
        if ocf_inr > 0:
            quality_pts += 2
            supporting.append(f"Positive operating cash flow (₹{ocf_inr:,.0f}).")
        else:
            red_flags.append("Negative operating cash flow reported.")
            opposing.append("Business is consuming cash from operations rather than generating it.")
    if revenue_growth_pct is not None:
        if revenue_growth_pct > 8.0:
            quality_pts += 1
            supporting.append(f"Positive revenue growth of {revenue_growth_pct}%.")
        elif revenue_growth_pct < 0:
            opposing.append(f"Revenue contraction ({revenue_growth_pct}%) signals demand headwinds.")
    if profit_growth_pct is not None and profit_growth_pct < -15.0:
        opposing.append(f"Net earnings decline of {profit_growth_pct}% requires investigation.")

    valuation_expensive = False
    valuation_attractive = False
    if pe_ratio is not None:
        if pe_ratio < 0:
            red_flags.append("Negative earnings (loss-making company; P/E invalid).")
        elif pe_ratio > 45.0:
            valuation_expensive = True
            opposing.append(f"Expensive valuation: P/E of {pe_ratio}x leaves minimal margin of safety.")
        elif pe_ratio <= 25.0 and (margin_of_safety_pct is None or margin_of_safety_pct >= -10.0):
            valuation_attractive = True
            supporting.append(f"Reasonable P/E multiple of {pe_ratio}x relative to earnings power.")

    if price_metrics.get("annualized_volatility_pct") and price_metrics["annualized_volatility_pct"] > 38.0:
        opposing.append(f"High 5-year price volatility ({price_metrics['annualized_volatility_pct']}% annualized).")

    # Classification Assignment
    if len(red_flags) >= 2 or (ocf_inr is not None and ocf_inr < 0 and debt_to_equity and debt_to_equity > 1.5):
        classification = CLASSIFICATION_AVOID
    elif not summary_res:
        classification = CLASSIFICATION_INVESTIGATE
        opposing.append("Full fundamental financial statements were unavailable; only exchange price history was verified.")
    elif debt_to_equity and debt_to_equity > 1.5 or (eps is not None and eps <= 0):
        classification = CLASSIFICATION_HIGH_RISK
    elif quality_pts >= 5 and valuation_attractive:
        classification = CLASSIFICATION_STRONG_ATTRACTIVE
    elif quality_pts >= 5 and valuation_expensive:
        classification = CLASSIFICATION_STRONG_EXPENSIVE
    elif quality_pts >= 4:
        classification = CLASSIFICATION_STRONG_EXPENSIVE if (margin_of_safety_pct is not None and margin_of_safety_pct < -20) else CLASSIFICATION_STRONG_ATTRACTIVE
    else:
        classification = CLASSIFICATION_INVESTIGATE

    mkt_time = chart_meta.get("regularMarketTime")
    data_date = (
        datetime.fromtimestamp(mkt_time, tz=timezone.utc).strftime("%Y-%m-%d")
        if isinstance(mkt_time, (int, float))
        else now_iso[:10]
    )

    company_name = (
        chart_meta.get("longName")
        or chart_meta.get("shortName")
        or (listed_record.company_name if listed_record else norm)
    )

    officers = [
        {"name": o.get("name"), "title": o.get("title")}
        for o in (profile.get("companyOfficers") or [])[:5]
        if o.get("name")
    ]

    return {
        "symbol": norm,
        "company_name": company_name,
        "exchange": chart_meta.get("exchangeName") or (listed_record.exchange if listed_record else "NSE"),
        "isin": listed_record.isin if listed_record else "DATA UNAVAILABLE",
        "sector": profile.get("sector") or "DATA UNAVAILABLE",
        "industry": profile.get("industry") or "DATA UNAVAILABLE",
        "website": profile.get("website") or "DATA UNAVAILABLE",
        "business_model_summary": profile.get("longBusinessSummary") or "DATA UNAVAILABLE (Verify annual report / exchange filing).",
        "current_price_inr": price,
        "price_performance": price_metrics,
        "fundamentals": {
            "pe_ratio": _r2(pe_ratio),
            "pb_ratio": _r2(pb_ratio),
            "eps_inr": _r2(eps),
            "roe_pct": roe_pct,
            "roce_pct": roce_pct,
            "debt_to_equity": debt_to_equity,
            "operating_margin_pct": operating_margin_pct,
            "revenue_growth_pct": revenue_growth_pct,
            "net_profit_growth_pct": profit_growth_pct,
            "operating_cashflow_inr": ocf_inr,
            "free_cashflow_inr": fcf_inr,
            "multi_year_revenue_cagr_pct": stmt_metrics.get("multi_year_revenue_cagr_pct"),
            "multi_year_profit_cagr_pct": stmt_metrics.get("multi_year_profit_cagr_pct"),
            "positive_ocf_years": stmt_metrics.get("positive_ocf_years"),
            "yearly_financial_history": stmt_metrics.get("yearly_history"),
        },
        "governance_and_shareholding": {
            "promoter_or_insider_holding_pct": promoter_holding_pct,
            "institutional_holding_pct": institutional_holding_pct,
            "key_management": officers if officers else "DATA UNAVAILABLE",
            "promoter_pledging_pct": "DATA UNAVAILABLE (Check NSE/BSE Shareholding Pattern filing)",
            "auditor_qualifications_and_changes": "DATA UNAVAILABLE (Check Annual Report Independent Auditor section)",
            "related_party_transactions": "DATA UNAVAILABLE (Check Annual Report Note on Related Party Disclosures)",
            "legal_and_regulatory_risks": "DATA UNAVAILABLE (Check SEBI orders & Annual Report Contingent Liabilities)",
        },
        "valuation_analysis": {
            "intrinsic_value_estimate_inr": intrinsic_est,
            "margin_of_safety_pct": margin_of_safety_pct,
            "assumptions": [
                "Conservative Graham-adjusted earnings-power benchmark anchored to ~6.85% 10Y G-Sec yield",
                "Growth rate capped at 14% p.a. to avoid overpaying for cyclical peaks",
                "Estimate only — NOT a price target or guarantee",
            ],
            "downside_scenarios": downside_scenarios,
        },
        "classification": classification,
        "scores": {
            "quality_score_out_of_8": quality_pts,
            "risk_red_flags_count": len(red_flags),
        },
        "supporting_evidence": supporting,
        "opposing_evidence": opposing,
        "red_flags": red_flags,
        "provenance": {
            "source_url": bundle.get("source_url"),
            "publication_date": data_date,
            "data_date": data_date,
            "retrieval_timestamp": now_iso,
            "verification_status": bundle.get("verification_status"),
        },
    }


async def research_and_persist_company(db: Session, symbol: str) -> dict[str, Any]:
    """Fetch live company bundle, run deterministic analysis, and cache snapshot in DB."""
    norm = _normalize_indian_symbol(symbol)
    listed = db.query(ListedCompanyRecord).filter(ListedCompanyRecord.symbol == norm).first()
    bundle = await fetch_yahoo_company_bundle(norm)
    analysis = analyze_company_bundle(norm, bundle, listed)

    if analysis.get("verification_status") != "DATA_UNAVAILABLE":
        f = analysis["fundamentals"]
        g = analysis["governance_and_shareholding"]
        prov = analysis["provenance"]
        snap = db.query(CompanyFinancialSnapshot).filter(CompanyFinancialSnapshot.symbol == norm).first()
        if snap is None:
            snap = CompanyFinancialSnapshot(
                symbol=norm,
                company_name=analysis["company_name"],
                exchange=analysis["exchange"],
                sector=str(analysis.get("sector")),
                industry=str(analysis.get("industry")),
                current_price_inr=analysis.get("current_price_inr"),
                pe_ratio=f.get("pe_ratio"),
                pb_ratio=f.get("pb_ratio"),
                eps=f.get("eps_inr"),
                roe_pct=f.get("roe_pct"),
                roce_pct=f.get("roce_pct"),
                debt_to_equity=f.get("debt_to_equity"),
                operating_margin_pct=f.get("operating_margin_pct"),
                revenue_growth_pct=f.get("revenue_growth_pct"),
                net_profit_growth_pct=f.get("net_profit_growth_pct"),
                free_cashflow_inr=f.get("free_cashflow_inr"),
                promoter_holding_pct=g.get("promoter_or_insider_holding_pct"),
                classification=analysis["classification"],
                quality_score=analysis["scores"]["quality_score_out_of_8"],
                payload_json=json.dumps(analysis),
                source_url=str(prov.get("source_url")),
                data_date=prov.get("data_date"),
                verification_status=str(prov.get("verification_status")),
            )
            db.add(snap)
        else:
            snap.company_name = analysis["company_name"]
            snap.current_price_inr = analysis.get("current_price_inr")
            snap.pe_ratio = f.get("pe_ratio")
            snap.pb_ratio = f.get("pb_ratio")
            snap.roe_pct = f.get("roe_pct")
            snap.roce_pct = f.get("roce_pct")
            snap.debt_to_equity = f.get("debt_to_equity")
            snap.operating_margin_pct = f.get("operating_margin_pct")
            snap.revenue_growth_pct = f.get("revenue_growth_pct")
            snap.net_profit_growth_pct = f.get("net_profit_growth_pct")
            snap.free_cashflow_inr = f.get("free_cashflow_inr")
            snap.classification = analysis["classification"]
            snap.quality_score = analysis["scores"]["quality_score_out_of_8"]
            snap.payload_json = json.dumps(analysis)
            snap.data_date = prov.get("data_date")
            snap.verification_status = str(prov.get("verification_status"))
            snap.retrieved_at = datetime.now(timezone.utc)
        db.commit()

    return analysis
