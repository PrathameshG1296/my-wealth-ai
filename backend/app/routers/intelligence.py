"""Market intelligence, 10-agent orchestrator, 9-gate decision engine, fraud scanner, and beginner education."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.agents.orchestrator import orchestrate_agents
from app.agents.schemas import AgentInput, LanguageCode
from app.calculations.engine import calculate_sip
from app.data.sources import (
    DEMO_EDUCATIONAL_STOCKS,
    fetch_stock_quote,
    get_macro_intelligence,
    search_amfi_mutual_funds,
)
from app.database import get_db
from app.decision.engine import evaluate_central_decision
from app.models import DeviceSession, FinancialProfile, OwnerAccount, PortfolioHolding
from app.security import get_unlocked_owner

router = APIRouter(prefix="/api", tags=["Market & AI Intelligence"])


class AiQuestionRequest(BaseModel):
    question: str
    language: Optional[LanguageCode] = None
    symbol: Optional[str] = None
    allow_demo_data: bool = True


class DecisionEvaluateRequest(BaseModel):
    symbol_or_topic: str = "NIFTY50"
    asset_type: str = "general"  # stock | mutual_fund | sip | gold | fd | general
    proposed_amount_inr: Optional[float] = 5000.0
    horizon_years: Optional[int] = 7
    language: Optional[LanguageCode] = None
    allow_demo_fallback: bool = True
    query: str = ""
    scam_check_text: str = ""


class ScamCheckRequest(BaseModel):
    message_text: str
    language: Optional[LanguageCode] = None


def _build_profile_dict(profile: Optional[FinancialProfile]) -> dict:
    if not profile:
        return {}
    return {
        "monthly_income_inr": profile.monthly_income_inr,
        "monthly_expenses_inr": profile.monthly_expenses_inr,
        "total_savings_inr": profile.total_savings_inr,
        "loans_emi_monthly_inr": profile.loans_emi_monthly_inr,
        "total_debt_outstanding_inr": profile.total_debt_outstanding_inr,
        "emergency_fund_inr": profile.emergency_fund_inr,
        "existing_investments_inr": profile.existing_investments_inr,
        "monthly_investment_capacity_inr": profile.monthly_investment_capacity_inr,
        "investment_horizon_years": profile.investment_horizon_years,
        "risk_tolerance": profile.risk_tolerance,
    }


def _load_owner_context(db: Session, owner: OwnerAccount) -> tuple[dict, list[dict]]:
    profile = db.query(FinancialProfile).filter(FinancialProfile.owner_id == owner.id).first()
    holdings = db.query(PortfolioHolding).filter(PortfolioHolding.owner_id == owner.id).all()
    h_list = [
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
    return _build_profile_dict(profile), h_list


@router.get("/market/demo-stocks")
def list_demo_stocks(_: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner)):
    now_iso = datetime.now(timezone.utc).isoformat()
    return {
        "update_status": "DEMO_EDUCATIONAL",
        "is_live": False,
        "timestamp": now_iso,
        "notice": "These are static educational reference prices for beginner learning and paper trading, NOT live market prices.",
        "stocks": list(DEMO_EDUCATIONAL_STOCKS.values()),
    }


@router.get("/market/stock/{symbol}")
async def get_stock_quote(
    symbol: str,
    allow_demo_fallback: bool = Query(default=False),
    _: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner),
):
    return await fetch_stock_quote(symbol, allow_demo_fallback=allow_demo_fallback)


@router.get("/market/mutual-funds")
async def get_mutual_funds(
    q: str = Query(default=""),
    allow_demo_fallback: bool = Query(default=True),
    limit: int = Query(default=15, ge=1, le=50),
    _: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner),
):
    return await search_amfi_mutual_funds(query=q, allow_demo_fallback=allow_demo_fallback, limit=limit)


@router.get("/market/macro")
def get_macro(_: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner)):
    return get_macro_intelligence()


@router.post("/ai/evaluate")
async def evaluate_with_10_agents(
    req: DecisionEvaluateRequest,
    ctx: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner),
    db: Session = Depends(get_db),
):
    owner, _ = ctx
    lang: LanguageCode = req.language or owner.preferred_language  # type: ignore[assignment]
    profile_dict, holdings_list = _load_owner_context(db, owner)

    market_data: dict = {"update_status": "REFERENCE_BENCHMARK", "timestamp": datetime.now(timezone.utc).isoformat()}
    if req.asset_type == "stock" and req.symbol_or_topic:
        market_data = await fetch_stock_quote(req.symbol_or_topic, allow_demo_fallback=req.allow_demo_fallback)
    elif req.asset_type == "mutual_fund":
        mf = await search_amfi_mutual_funds(req.symbol_or_topic, allow_demo_fallback=req.allow_demo_fallback, limit=1)
        first = (mf.get("items") or [None])[0]
        market_data = {
            "name": first["scheme_name"] if first else req.symbol_or_topic,
            "price_inr": first["nav_inr"] if first else None,
            "source": mf.get("source", "AMFI"),
            "timestamp": mf.get("timestamp"),
            "update_status": mf.get("update_status", "UNAVAILABLE"),
        }

    inp = AgentInput(
        query=req.query or f"Evaluate {req.symbol_or_topic}",
        symbol_or_topic=req.symbol_or_topic,
        asset_type=req.asset_type,
        proposed_amount_inr=req.proposed_amount_inr,
        horizon_years=req.horizon_years,
        language=lang,
        profile_data=profile_dict,
        portfolio_holdings=holdings_list,
        market_data=market_data,
        macro_data=get_macro_intelligence(),
        scam_check_text=req.scam_check_text,
    )
    agent_reports, llm_note = await orchestrate_agents(inp)
    decision = evaluate_central_decision(inp, agent_reports)
    return {"decision": decision.model_dump(), "market_data": market_data, "llm_enrichment": llm_note}


@router.post("/ai/ask")
async def ask_beginner_assistant(
    req: AiQuestionRequest,
    ctx: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner),
    db: Session = Depends(get_db),
):
    """Beginner-friendly multilingual financial Q&A backed by deterministic math and the 10-agent system."""
    owner, _ = ctx
    lang: LanguageCode = req.language or owner.preferred_language  # type: ignore[assignment]
    q = req.question.strip()
    ql = q.lower()
    profile_dict, holdings_list = _load_owner_context(db, owner)

    market_data = {"update_status": "REFERENCE_BENCHMARK", "timestamp": datetime.now(timezone.utc).isoformat()}
    if req.symbol:
        market_data = await fetch_stock_quote(req.symbol, allow_demo_fallback=req.allow_demo_data)

    # Beginner-friendly direct FAQ answers in Hindi, Marathi, and English
    direct_answer = ""
    if "sip" in ql or "एसआईपी" in ql or "एसआयपी" in ql:
        sample = calculate_sip(3000, 12, 10)
        direct_answer = {
            "hi": f"SIP (सिस्टमैटिक इन्वेस्टमेंट प्लान) का मतलब है हर महीने थोड़ा-थोड़ा पैसा (जैसे ₹1,000 या ₹3,000) म्यूचुअल फंड में जमा करना। उदाहरण: ₹3,000/माह 10 साल तक 12% अनुमानित दर पर रखने से कुल जमा ₹3,60,000 लगभग ₹6,97,017 बन सकता है (यह एक अनुमान है, गारंटी नहीं)।",
            "mr": f"SIP (सिस्टिमॅटिक इन्व्हेस्टमेंट प्लॅन) म्हणजे दरमहा थोडे-थोडे पैसे (उदा. ₹1,000 किंवा ₹3,000) म्युच्युअल फंडमध्ये गुंतवणे. उदाहरण: ₹3,000/महिना 10 वर्षे 12% अंदाजित दराने ठेवल्यास एकूण ₹3,60,000 चे सुमारे ₹6,97,017 होऊ शकतात (हा अंदाज आहे, हमी नाही).",
            "en": f"SIP (Systematic Investment Plan) means investing a small fixed amount (like ₹1,000 or ₹3,000) every month into a mutual fund. Example: ₹3,000/month for 10 years at 12% estimated return turns ₹3,60,000 invested into ~₹{sample['projected_future_value_inr']:,.0f} (estimate, not guaranteed).",
        }[lang]
    elif any(k in ql for k in ["save", "बचा", "बचत", "capacity", "कितना"]):
        inc = float(profile_dict.get("monthly_income_inr") or 0)
        exp = float(profile_dict.get("monthly_expenses_inr") or 0)
        emi = float(profile_dict.get("loans_emi_monthly_inr") or 0)
        if inc > 0:
            surplus = max(0.0, inc - exp - emi)
            direct_answer = {
                "hi": f"आपकी प्रोफ़ाइल के अनुसार (आय ₹{inc:,.0f} - खर्च ₹{exp:,.0f} - EMI ₹{emi:,.0f}), आपकी मासिक बचत क्षमता लगभग ₹{surplus:,.0f} है। पहले 6 महीने का इमरजेंसी फंड पूरा करें, फिर बाकी राशि SIP में लगाएं।",
                "mr": f"तुमच्या प्रोफाइलनुसार (उत्पन्न ₹{inc:,.0f} - खर्च ₹{exp:,.0f} - EMI ₹{emi:,.0f}), तुमची मासिक बचत क्षमता सुमारे ₹{surplus:,.0f} आहे. आधी 6 महिन्यांचा आपत्कालीन निधी पूर्ण करा.",
                "en": f"Based on your profile (Income ₹{inc:,.0f} - Expenses ₹{exp:,.0f} - EMI ₹{emi:,.0f}), your estimated monthly surplus is ₹{surplus:,.0f}. Secure 6 months of emergency fund first, then invest via SIP.",
            }[lang]
        else:
            direct_answer = {
                "hi": "सटीक बचत जानने के लिए 'मेरी वित्तीय प्रोफ़ाइल' में अपनी मासिक आय और खर्च दर्ज करें। सामान्य नियम: आय का कम से कम 20% बचाना अच्छा लक्ष्य होता है।",
                "mr": "अचूक बचत मोजण्यासाठी 'माझे आर्थिक प्रोफाइल' मध्ये तुमचे मासिक उत्पन्न आणि खर्च भरा. सामान्य नियम: उत्पन्नाच्या किमान 20% बचत करणे चांगले असते.",
                "en": "Enter your monthly income and expenses in My Financial Profile for an exact surplus calculation. A simple rule of thumb is saving at least 20% of income.",
            }[lang]
    elif any(k in ql for k in ["fall", "falling", "crash", "गिर", "पडत", "नुकसान"]):
        direct_answer = {
            "hi": "शेयर या बाजार के गिरने के मुख्य कारण होते हैं: मुनाफा कम आना, वैश्विक अर्थव्यवस्था की चिंता, ब्याज दरें, या ज़्यादा कीमत (Overvaluation) के बाद मुनाफावसूली। घबराकर बेचने से पहले कंपनी के बुनियादी आंकड़े और अपना समय-क्षितिज देखें।",
            "mr": "शेअर किंवा बाजार पडण्याची मुख्य कारणे: कंपनीचा नफा कमी होणे, जागतिक आर्थिक चिंता, व्याजदर किंवा जास्त किमतीनंतर नफावसुली. घाबरून विकण्यापूर्वी कंपनीची मूलभूत स्थिती आणि तुमची मुदत तपासा.",
            "en": "Stocks typically fall due to weaker earnings, global macro/interest-rate worries, sector headwinds, or profit booking after high valuations. Avoid panic selling before checking fundamentals and your goal horizon.",
        }[lang]

    inp = AgentInput(
        query=q,
        symbol_or_topic=req.symbol or "GENERAL_GUIDANCE",
        asset_type="stock" if req.symbol else "general",
        language=lang,
        profile_data=profile_dict,
        portfolio_holdings=holdings_list,
        market_data=market_data,
        macro_data=get_macro_intelligence(),
        scam_check_text=q,
    )
    agent_reports, llm_note = await orchestrate_agents(inp)
    decision = evaluate_central_decision(inp, agent_reports)

    return {
        "language": lang,
        "direct_answer": direct_answer or llm_note or decision.plain_language_summary,
        "decision": decision.model_dump(),
        "llm_enrichment": llm_note,
    }


@router.post("/ai/scam-check")
async def check_scam_message(
    req: ScamCheckRequest,
    ctx: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner),
    db: Session = Depends(get_db),
):
    owner, _ = ctx
    lang: LanguageCode = req.language or owner.preferred_language  # type: ignore[assignment]
    profile_dict, holdings_list = _load_owner_context(db, owner)
    inp = AgentInput(
        query=req.message_text,
        scam_check_text=req.message_text,
        symbol_or_topic="SCAM_AUDIT",
        asset_type="general",
        language=lang,
        profile_data=profile_dict,
        portfolio_holdings=holdings_list,
        market_data={"update_status": "REALTIME_SCAN", "timestamp": datetime.now(timezone.utc).isoformat()},
        macro_data=get_macro_intelligence(),
    )
    agent_reports, _ = await orchestrate_agents(inp)
    decision = evaluate_central_decision(inp, agent_reports)
    fraud_report = next((a for a in agent_reports if a.agent_id == "fraud_verification"), None)
    return {
        "is_scam_risk": bool(fraud_report and fraud_report.critical_safety_flag),
        "verdict": decision.verdict,
        "fraud_agent": fraud_report.model_dump() if fraud_report else None,
        "checklist": {
            "hi": [
                "क्या वे 'गारंटीड रिटर्न' या 'पैसा डबल' का वादा कर रहे हैं? -> 100% सावधान रहें!",
                "क्या सलाह Telegram/WhatsApp के अनजान ग्रुप से आ रही है? -> SEBI पंजीकरण जाँचें।",
                "क्या आपसे अनजान APK ऐप डाउनलोड करने या निजी खाते में UPI करने को कहा गया? -> तुरंत ब्लॉक करें।",
            ],
            "mr": [
                "ते 'खात्रीशीर परतावा' किंवा 'पैसे दुप्पट' होण्याचे आश्वासन देत आहेत का? -> 100% सावध राहा!",
                "सल्ला अनोळखी Telegram/WhatsApp ग्रुपवरून येत आहे का? -> SEBI नोंदणी तपासा.",
                "तुम्हाला अनोळखी APK अ‍ॅप किंवा वैयक्तिक खात्यात पैसे पाठवायला सांगितले का? -> लगेच थांबा.",
            ],
            "en": [
                "Are they promising 'guaranteed returns' or 'double money'? -> Major scam signal!",
                "Is the tip from an anonymous WhatsApp/Telegram VIP group? -> Verify SEBI registration on sebi.gov.in.",
                "Are they asking you to install unknown APK files or pay to a personal UPI/bank account? -> Block immediately.",
            ],
        }[lang],
    }


@router.get("/education/lessons")
def get_beginner_lessons(
    lang: LanguageCode = Query(default="hi"),
):
    lessons = [
        {
            "id": "emergency_fund",
            "title": {
                "hi": "1. इमरजेंसी फंड क्या है? (सबसे पहला कदम)",
                "mr": "1. आपत्कालीन निधी म्हणजे काय? (पहिले पाऊल)",
                "en": "1. What is an Emergency Fund? (Step #1)",
            }[lang],
            "summary": {
                "hi": "बीमारी या नौकरी जाने जैसी आकस्मिक स्थिति के लिए 6 महीने के खर्च के बराबर सुरक्षित पैसा (बैंक/FD/लिक्विड फंड)। उदाहरण: अगर मासिक खर्च ₹25,000 है, तो ₹1,50,000 अलग रखें।",
                "mr": "आजारीपण किंवा नोकरी जाण्यासारख्या आणीबाणीसाठी 6 महिन्यांच्या खर्चाइतके सुरक्षित पैसे. उदाहरण: मासिक खर्च ₹25,000 असल्यास ₹1,50,000 बाजूला ठेवा.",
                "en": "Safe cash equal to 6 months of expenses for emergencies. Example: If monthly expenses are ₹25,000, keep ₹1,50,000 in a bank/FD/liquid fund before investing in stocks.",
            }[lang],
            "example_inr": "₹25,000 × 6 = ₹1,50,000",
        },
        {
            "id": "what_is_sip",
            "title": {
                "hi": "2. SIP और कंपाउंडिंग क्या है?",
                "mr": "2. SIP आणि चक्रवाढ व्याज (Compounding) म्हणजे काय?",
                "en": "2. What is SIP & Compounding?",
            }[lang],
            "summary": {
                "hi": "हर महीने एक तय राशि (जैसे ₹2,000) म्यूचुअल फंड में लगाना SIP है। समय के साथ मुनाफे पर भी मुनाफा मिलता है, जिसे कंपाउंडिंग कहते हैं।",
                "mr": "दरमहा ठराविक रक्कम (उदा. ₹2,000) म्युच्युअल फंडात गुंतवणे म्हणजे SIP. वेळेनुसार नफ्यावरही नफा मिळतो, याला चक्रवाढ म्हणतात.",
                "en": "Investing a fixed rupee amount monthly (e.g. ₹2,000) into a mutual fund. Over years, returns earn further returns—this snowball effect is compounding.",
            }[lang],
            "example_inr": "₹2,000/month × 15 years @ 12% est. ≈ ₹10.09 Lakh (Invested ₹3.60 Lakh)",
        },
        {
            "id": "inflation_silent_tax",
            "title": {
                "hi": "3. महंगाई (Inflation) आपके पैसे को कैसे कम करती है?",
                "mr": "3. महागाई तुमच्या पैशाचे मूल्य कसे कमी करते?",
                "en": "3. How Inflation Shrinks Idle Cash",
            }[lang],
            "summary": {
                "hi": "अगर आज कोई सामान ₹10,000 का है और महंगाई 6% है, तो 10 साल बाद वही सामान लगभग ₹17,908 का होगा। इसलिए सिर्फ तिजोरी में कैश रखने से पैसा घटता है।",
                "mr": "आज ₹10,000 ला मिळणारी वस्तू 6% महागाईने 10 वर्षांनी सुमारे ₹17,908 ला मिळेल. त्यामुळे फक्त रोख पैसे घरात ठेवल्याने खरेदी क्षमता घटते.",
                "en": "At 6% inflation, something costing ₹10,000 today will cost ~₹17,908 in 10 years. Idle cash loses purchasing power over time.",
            }[lang],
            "example_inr": "₹10,000 today → ₹17,908 in 10 years @ 6%",
        },
        {
            "id": "direct_vs_regular",
            "title": {
                "hi": "4. Direct vs Regular म्यूचुअल फंड और जोखिम सुरक्षा",
                "mr": "4. Direct विरुद्ध Regular म्युच्युअल फंड आणि सुरक्षा",
                "en": "4. Direct vs Regular Mutual Funds & Scam Safety",
            }[lang],
            "summary": {
                "hi": "Direct Plan में एजेंट कमीशन (लगभग 0.5%–1% सालाना) बचता है। साथ ही कभी भी 'पक्का डबल मुनाफा' बताने वाले मैसेज पर भरोसा न करें।",
                "mr": "Direct Plan मध्ये एजंट कमिशन (सुमारे 0.5%–1% वार्षिक) वाचते. तसेच 'खात्रीशीर दुप्पट नफा' सांगणाऱ्या संदेशांवर कधीही विश्वास ठेवू नका.",
                "en": "Direct plans save ~0.5%–1% annual distributor commission. Never trust anyone promising guaranteed returns or stock tips on Telegram/WhatsApp.",
            }[lang],
            "example_inr": "Saving 1% fee on ₹10 Lakh = ₹10,000 saved every year",
        },
    ]
    return {"language": lang, "lessons": lessons}
