"""Tests for 10 AI agents, 9-gate central decision engine safety vetoes, 3 languages, and portfolio/paper trade."""

from __future__ import annotations


def _setup_owner(client):
    client.post(
        "/api/auth/register-owner",
        json={
            "full_name": "Meera Kulkarni",
            "email": "meera@mywealth.local",
            "password": "StrongVault#2026!",
            "pin": "739152",
            "preferred_language": "mr",
        },
    )


def test_ten_agents_and_scam_safety_veto(client):
    _setup_owner(client)
    # Critical scam red flag MUST trigger AVOID and safety veto even if query sounds positive
    resp = client.post(
        "/api/ai/evaluate",
        json={
            "symbol_or_topic": "VIP_TIP",
            "asset_type": "general",
            "language": "hi",
            "scam_check_text": "Join Telegram VIP channel for 100% guaranteed return and double your money in 7 days!",
        },
    )
    assert resp.status_code == 200
    dec = resp.json()["decision"]
    assert len(dec["agent_reports"]) == 10
    assert len(dec["gates"]) == 9
    assert dec["safety_veto_triggered"] is True
    assert dec["verdict"] == "AVOID"


def test_missing_live_stock_data_returns_insufficient_data_not_fake_price(client):
    _setup_owner(client)
    # Non-existent ticker with allow_demo_fallback=False must NOT invent synthetic price
    quote = client.get("/api/market/stock/NONEXISTENT999?allow_demo_fallback=false")
    assert quote.status_code == 200
    assert quote.json()["update_status"] == "UNAVAILABLE"
    assert quote.json()["price_inr"] is None

    eval_resp = client.post(
        "/api/ai/evaluate",
        json={
            "symbol_or_topic": "NONEXISTENT999",
            "asset_type": "stock",
            "allow_demo_fallback": False,
            "language": "en",
        },
    )
    assert eval_resp.status_code == 200
    assert eval_resp.json()["decision"]["verdict"] == "INSUFFICIENT DATA"


def test_emergency_fund_shortfall_vetoes_stock_investment(client):
    _setup_owner(client)
    # Set critical emergency fund shortfall (expenses 40,000, efund only 20,000 = 0.5 months)
    client.put("/api/profile", json={"monthly_expenses_inr": 40000, "emergency_fund_inr": 20000})
    resp = client.post(
        "/api/ai/evaluate",
        json={
            "symbol_or_topic": "TCS.NS",
            "asset_type": "stock",
            "allow_demo_fallback": True,
            "language": "mr",
        },
    )
    assert resp.status_code == 200
    dec = resp.json()["decision"]
    assert dec["safety_veto_triggered"] is True
    assert dec["verdict"] == "WAIT"


def test_three_languages_beginner_qa_and_lessons(client):
    _setup_owner(client)
    for lang in ("hi", "mr", "en"):
        ask = client.post("/api/ai/ask", json={"question": "What is SIP?", "language": lang})
        assert ask.status_code == 200
        assert ask.json()["language"] == lang
        assert len(ask.json()["direct_answer"]) > 20

        lessons = client.get(f"/api/education/lessons?lang={lang}")
        assert lessons.status_code == 200
        assert len(lessons.json()["lessons"]) >= 4


def test_portfolio_sips_goals_and_paper_trading(client):
    _setup_owner(client)
    # Portfolio
    assert client.post(
        "/api/portfolio",
        json={
            "asset_category": "gold",
            "symbol_or_code": "GOLDBEES",
            "name": "Gold ETF",
            "quantity": 100,
            "avg_buy_price_inr": 60,
            "current_price_inr": 64.5,
        },
    ).status_code == 201
    port = client.get("/api/portfolio").json()
    assert port["allocation"]["total_current_value_inr"] == 6450.0

    # SIP
    assert client.post(
        "/api/sips",
        json={"fund_name": "Nifty 50 Index", "monthly_amount_inr": 3000, "duration_years": 10},
    ).status_code == 201
    assert client.get("/api/sips").json()["total_monthly_commitment_inr"] == 3000.0

    # Goal
    assert client.post(
        "/api/goals",
        json={"title": "Home Downpayment", "target_amount_inr": 1500000, "target_years": 7},
    ).status_code == 201
    assert len(client.get("/api/goals").json()["goals"]) == 1

    # Paper trading
    buy = client.post("/api/paper-trade", json={"symbol": "TCS.NS", "side": "BUY", "quantity": 10})
    assert buy.status_code == 201
    assert buy.json()["virtual_cash_inr"] < 1000000.0
    assert len(buy.json()["positions"]) == 1
