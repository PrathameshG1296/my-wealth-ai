"""Tests for Modules 1-8: Company Analysis, Stock Classification, MF Risk Research, SIP Scenarios, Scanner, 10-Q Reports."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

from app.calculations.engine import calculate_sip_scenarios
from app.models import CompanyFinancialSnapshot, ListedCompanyRecord, MutualFundResearchRecord
from app.research.beginner_report import build_ten_question_report
from app.research.mf_engine import analyze_mf_scheme_payload, compare_mutual_funds
from app.research.stock_engine import (
    CLASSIFICATION_AVOID,
    CLASSIFICATION_STRONG_ATTRACTIVE,
    CLASSIFICATION_UNAVAILABLE,
    analyze_company_bundle,
)


def _sample_company_bundle(pe=18.0, roe=0.22, dte=15.0, ocf=500000000, rev_g=0.14, pat_g=0.16, eps=45.0, price=810.0):
    return {
        "symbol": "SAMPLE.NS",
        "source_url": "https://query1.finance.yahoo.com/v10/finance/quoteSummary/SAMPLE.NS",
        "retrieval_timestamp": datetime.now(timezone.utc).isoformat(),
        "verification_status": "VERIFIED_PUBLIC_FILING_AND_EXCHANGE",
        "chart_result": {
            "meta": {"longName": "Sample Quality India Ltd", "exchangeName": "NSE", "regularMarketPrice": price, "regularMarketTime": 1760000000},
            "timestamp": [1700000000 + i * 2592000 for i in range(15)],
            "indicators": {"quote": [{"close": [price * (0.9 + i * 0.01) for i in range(15)], "volume": [100000] * 15}]},
        },
        "summary_result": {
            "assetProfile": {"sector": "Information Technology", "industry": "IT Services", "longBusinessSummary": "Provides enterprise software services."},
            "financialData": {
                "currentPrice": {"raw": price},
                "returnOnEquity": {"raw": roe},
                "debtToEquity": {"raw": dte},
                "operatingMargins": {"raw": 0.24},
                "revenueGrowth": {"raw": rev_g},
                "earningsGrowth": {"raw": pat_g},
                "operatingCashflow": {"raw": ocf},
                "freeCashflow": {"raw": ocf * 0.8},
            },
            "defaultKeyStatistics": {"trailingEps": {"raw": eps}, "priceToBook": {"raw": 4.2}, "heldPercentInsiders": {"raw": 0.52}, "heldPercentInstitutions": {"raw": 0.28}},
            "summaryDetail": {"trailingPE": {"raw": pe}},
            "incomeStatementHistory": {
                "incomeStatementHistory": [
                    {"endDate": {"fmt": "2026-03-31"}, "totalRevenue": {"raw": 2000000000}, "ebit": {"raw": 480000000}, "netIncome": {"raw": 350000000}},
                    {"endDate": {"fmt": "2025-03-31"}, "totalRevenue": {"raw": 1700000000}, "ebit": {"raw": 400000000}, "netIncome": {"raw": 290000000}},
                ]
            },
            "balanceSheetHistory": {
                "balanceSheetHistory": [
                    {"totalAssets": {"raw": 1800000000}, "totalCurrentLiabilities": {"raw": 300000000}, "longTermDebt": {"raw": 100000000}, "totalStockholderEquity": {"raw": 1200000000}},
                    {"totalAssets": {"raw": 1600000000}, "totalCurrentLiabilities": {"raw": 280000000}, "longTermDebt": {"raw": 120000000}, "totalStockholderEquity": {"raw": 1050000000}},
                ]
            },
            "cashflowStatementHistory": {
                "cashflowStatementHistory": [
                    {"totalCashFromOperatingActivities": {"raw": ocf}, "capitalExpenditures": {"raw": -50000000}},
                    {"totalCashFromOperatingActivities": {"raw": ocf * 0.9}, "capitalExpenditures": {"raw": -40000000}},
                ]
            },
        },
    }


def test_stock_classification_attractive_vs_avoid_vs_unavailable():
    good = analyze_company_bundle("SAMPLE.NS", _sample_company_bundle())
    assert good["classification"] == CLASSIFICATION_STRONG_ATTRACTIVE
    assert good["fundamentals"]["roce_pct"] == 32.0  # 480M / (1800M - 300M) = 32%
    assert "DATA UNAVAILABLE" in good["governance_and_shareholding"]["promoter_pledging_pct"]
    assert len(good["supporting_evidence"]) >= 2

    bad = analyze_company_bundle("RISKY.NS", _sample_company_bundle(pe=-5.0, roe=0.02, dte=250.0, ocf=-100000000, eps=-4.0))
    assert bad["classification"] == CLASSIFICATION_AVOID
    assert len(bad["red_flags"]) >= 2

    missing = analyze_company_bundle("UNKNOWN.NS", {"verification_status": "DATA_UNAVAILABLE", "source_url": "x", "error": "DATA UNAVAILABLE"})
    assert missing["classification"] == CLASSIFICATION_UNAVAILABLE


def test_mutual_fund_metrics_and_fair_comparison():
    start = datetime(2021, 1, 1, tzinfo=timezone.utc)
    # Generate 4.5 years of deterministic upward NAV points
    history = []
    nav = 100.0
    for day in range(0, 1650, 15):
        dt = start + timedelta(days=day)
        nav *= 1.005  # steady ~12.8% annual
        history.append({"date": dt.strftime("%d-%m-%Y"), "nav": f"{nav:.4f}"})
    history.reverse()

    direct_raw = {
        "scheme_code": "120716",
        "scheme_name": "Test Nifty 50 Index Fund - Direct Plan - Growth",
        "amc": "Test AMC",
        "category": "Index Fund",
        "nav_history": history,
        "source_url": "https://api.mfapi.in/mf/120716",
        "verification_status": "VERIFIED_AMFI_HISTORICAL_API",
    }
    regular_raw = {
        **direct_raw,
        "scheme_code": "120717",
        "scheme_name": "Test Nifty 50 Index Fund - Regular Plan - IDCW",
    }

    mf1 = analyze_mf_scheme_payload(direct_raw)
    mf2 = analyze_mf_scheme_payload(regular_raw)
    assert mf1["plan_type"] == "Direct"
    assert mf1["option_type"] == "Growth"
    assert mf1["returns"]["cagr_3y_pct"] > 0
    assert mf1["risk_metrics"]["sharpe_ratio"] is not None
    assert "DATA UNAVAILABLE" in mf1["factsheet_disclosures"]["expense_ratio_pct"]

    cmp_res = compare_mutual_funds([mf2, mf1])
    assert cmp_res["compared"][0]["scheme_code"] == "120716"  # Direct Growth wins over Regular IDCW


def test_sip_multi_scenario_stress():
    res = calculate_sip_scenarios(5000, 10, base_return_pct=12.0, inflation_pct=6.0, goal_target_inr=800000)
    assert len(res["scenarios"]) == 4
    assert res["scenarios"][0]["estimated_post_tax_value_inr"] < res["scenarios"][2]["estimated_post_tax_value_inr"]
    assert res["possible_loss_awareness"]["estimated_interim_20pct_drop_on_2y_corpus_inr"] > 0


def test_beginner_ten_question_reports_in_all_three_languages():
    good = analyze_company_bundle("SAMPLE.NS", _sample_company_bundle())
    for lang in ("hi", "mr", "en"):
        rep = build_ten_question_report(
            lang=lang,
            asset_type="stock",
            symbol_or_topic="SAMPLE.NS",
            company_analysis=good,
            mf_analysis={},
            final_decision="Suitable for further consideration",
            supporting_evidence=good["supporting_evidence"],
            opposing_evidence=good["opposing_evidence"],
            profile_data={},
        )
        assert len(rep["questions"]) == 10
        assert len(rep["glossary"]) >= 5


def test_research_endpoints_scanner_and_decision_api(client):
    client.post(
        "/api/auth/register-owner",
        json={
            "full_name": "Suresh Patil",
            "email": "suresh@mywealth.local",
            "password": "StrongVault#2026!",
            "pin": "582914",
            "preferred_language": "mr",
        },
    )

    # Seed verified DB records directly to test search & scanner deterministically offline
    from app import database
    db = database.SessionLocal()
    try:
        db.add(
            ListedCompanyRecord(
                symbol="TCS.NS",
                base_symbol="TCS",
                company_name="Tata Consultancy Services Limited",
                exchange="NSE",
                series="EQ",
                isin="INE467B01029",
                source_url="https://nsearchives.nseindia.com/content/equities/EQUITY_L.csv",
            )
        )
        sample = analyze_company_bundle("TCS.NS", _sample_company_bundle())
        db.add(
            CompanyFinancialSnapshot(
                symbol="TCS.NS",
                company_name="Tata Consultancy Services Limited",
                exchange="NSE",
                sector="IT Services",
                industry="Software",
                current_price_inr=810.0,
                pe_ratio=18.0,
                pb_ratio=4.2,
                eps=45.0,
                roe_pct=22.0,
                roce_pct=32.0,
                debt_to_equity=0.15,
                operating_margin_pct=24.0,
                revenue_growth_pct=14.0,
                net_profit_growth_pct=16.0,
                free_cashflow_inr=400000000.0,
                classification=CLASSIFICATION_STRONG_ATTRACTIVE,
                quality_score=8.0,
                payload_json=json.dumps(sample),
                source_url="https://query1.finance.yahoo.com",
                data_date="2026-12-12",
                verification_status="VERIFIED_PUBLIC_FILING_AND_EXCHANGE",
            )
        )
        db.add(
            MutualFundResearchRecord(
                scheme_code="120716",
                scheme_name="UTI Nifty 50 Index Fund - Direct Growth",
                amc="UTI Mutual Fund",
                plan_type="Direct",
                option_type="Growth",
                category="Index Fund",
                nav_inr=162.45,
                nav_date="2026-12-11",
                cagr_3y_pct=14.0,
                cagr_5y_pct=15.5,
                std_dev_pct=13.2,
                sharpe_ratio=0.72,
                max_drawdown_pct=18.0,
                payload_json=json.dumps({"scheme_code": "120716"}),
                source_url="https://api.mfapi.in/mf/120716",
                verification_status="VERIFIED_AMFI_HISTORICAL_API",
            )
        )
        db.commit()
    finally:
        db.close()

    # Search listed company directory
    search = client.get("/api/research/companies/search?q=TCS")
    assert search.status_code == 200
    assert search.json()["items"][0]["base_symbol"] == "TCS"

    # Run opportunity scanner
    scan = client.post("/api/research/scanner/run", json={})
    assert scan.status_code == 200
    shortlists = scan.json()["shortlists"]
    assert len(shortlists["financially_healthy_companies"]) == 1
    assert len(shortlists["suitable_mutual_funds"]) == 1

    # SIP scenarios endpoint
    scen = client.post("/api/calc/sip-scenarios", json={"monthly_investment_inr": 5000, "years": 10})
    assert scen.status_code == 200
    assert len(scen.json()["scenarios"]) == 4

    # Full Module 7 decision on unavailable symbol -> More research required
    dec = client.post("/api/research/decide", json={"asset_type": "stock", "symbol_or_code": "NONEXISTENT777", "language": "hi"})
    assert dec.status_code == 200
    d = dec.json()["decision"]
    assert d["final_decision_label"] == "More research required"
    assert len(d["supporting_evidence"]) >= 1
    assert len(d["opposing_evidence"]) >= 1
    assert len(d["beginner_ten_qa_report"]["questions"]) == 10
