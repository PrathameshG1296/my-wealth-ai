"""Tests for the 22-Category Research System, Multi Cap SEBI 25/25/25 & Look-Through Exposure, and Personal Calculator."""

from __future__ import annotations

from app.research.category_engine import CATEGORIES, list_all_categories


def test_all_22_categories_registered_in_three_languages():
    assert len(CATEGORIES) == 22
    mf_count = sum(1 for c in CATEGORIES if c["group"] == "mutual_funds")
    other_count = sum(1 for c in CATEGORIES if c["group"] == "other")
    assert mf_count == 12
    assert other_count == 10

    for lang in ("hi", "mr", "en"):
        listed = list_all_categories(lang)
        assert len(listed) == 22


def test_category_api_multi_cap_holdings_import_lookthrough_and_overlap(client):
    client.post(
        "/api/auth/register-owner",
        json={
            "full_name": "Kavita Joshi",
            "email": "kavita@mywealth.local",
            "password": "StrongVault#2026!",
            "pin": "648291",
            "preferred_language": "hi",
        },
    )

    cats = client.get("/api/categories?lang=mr")
    assert cats.status_code == 200
    assert len(cats.json()["categories"]) == 22

    # Import verified AMC portfolio disclosures for two Multi Cap schemes
    csv_a = (
        "company_name,symbol,market_cap_bucket,sector,allocation_pct\n"
        "HDFC Bank Ltd,HDFCBANK,Large Cap,Banking,30.0\n"
        "Persistent Systems Ltd,PERSISTENT,Mid Cap,IT,30.0\n"
        "KPIT Technologies Ltd,KPITTECH,Small Cap,IT,30.0\n"
    )
    csv_b = (
        "company_name,symbol,market_cap_bucket,sector,allocation_pct\n"
        "HDFC Bank Ltd,HDFCBANK,Large Cap,Banking,26.0\n"
        "Federal Bank Ltd,FEDERALBNK,Mid Cap,Banking,28.0\n"
        "CDSL Ltd,CDSL,Small Cap,Finance,27.0\n"
    )

    r1 = client.post(
        "/api/categories/mutual-funds/149368/holdings-import",
        json={"source_url": "https://www.hdfcfund.com", "disclosure_date": "2026-11-30", "csv_text": csv_a},
    )
    assert r1.status_code == 200
    assert r1.json()["imported_count"] == 3

    r2 = client.post(
        "/api/categories/mutual-funds/149303/holdings-import",
        json={"source_url": "https://www.bandhanmutual.com", "disclosure_date": "2026-11-30", "csv_text": csv_b},
    )
    assert r2.status_code == 200

    # Verify look-through & overlap helper directly
    from app import database
    from app.research.category_engine import _compute_mf_holdings_and_overlap

    db = database.SessionLocal()
    try:
        res = _compute_mf_holdings_and_overlap(db, ["149368", "149303"], 100000.0)
        assert res["status"] == "VERIFIED_AMC_DISCLOSURE"
        assert res["multi_cap_sebi_check"]["149368"]["meets_sebi_25_25_25_rule"] is True
        assert res["multi_cap_sebi_check"]["149303"]["meets_sebi_25_25_25_rule"] is True
        # HDFCBANK appears in both schemes -> overlap detected
        assert any(o["symbol"] == "HDFCBANK" and o["held_in_schemes_count"] == 2 for o in res["overlapping_holdings"])
        # Look-through exposure for ₹50,000 per fund: HDFCBANK = 50k*0.30 + 50k*0.26 = 28,000
        hdfc_row = next(r for r in res["look_through_exposure"] if r["symbol"] == "HDFCBANK")
        assert hdfc_row["estimated_lookthrough_inr"] == 28000.0

        # Unimported scheme must strictly report DATA_UNAVAILABLE (never fabricate!)
        unimp = _compute_mf_holdings_and_overlap(db, ["999999"], 100000.0)
        assert unimp["status"] == "DATA_UNAVAILABLE"
    finally:
        db.close()


def test_statutory_ppf_research_and_personal_calculator(client):
    client.post(
        "/api/auth/register-owner",
        json={
            "full_name": "Rohan Kulkarni",
            "email": "rohan@mywealth.local",
            "password": "StrongVault#2026!",
            "pin": "391746",
            "preferred_language": "en",
        },
    )
    res = client.post(
        "/api/categories/ppf/research",
        json={"monthly_amount_inr": 5000, "lump_sum_inr": 100000, "horizon_years": 15, "language": "en"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["category"]["id"] == "ppf"
    assert body["data_status"] == "OFFICIAL_STATUTORY_RULES"
    assert len(body["personal_investment_calculator"]["sip_scenarios"]["scenarios"]) == 4
    assert len(body["personal_investment_calculator"]["lump_sum_scenarios"]) == 4
