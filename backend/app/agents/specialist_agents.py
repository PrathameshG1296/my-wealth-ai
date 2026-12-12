"""Implementation of all 10 Real Specialist AI Experts grounded in deterministic research engines."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Callable

from app.agents.schemas import AgentInput, AgentOutput, EvidenceRef, LanguageCode
from app.calculations.engine import (
    calculate_asset_allocation,
    calculate_sip_scenarios,
    check_emergency_fund,
    detect_portfolio_overlap,
    estimate_indian_tax,
)
from app.research.stock_engine import (
    CLASSIFICATION_AVOID,
    CLASSIFICATION_HIGH_RISK,
    CLASSIFICATION_STRONG_ATTRACTIVE,
    CLASSIFICATION_STRONG_EXPENSIVE,
)

SCAM_RED_FLAGS = [
    r"guaranteed\s*return",
    r"double\s*(your\s*)?money",
    r"zero\s*risk",
    r"100%\s*profit",
    r"whatsapp\s*(group|tip)",
    r"telegram\s*(channel|tip|vip)",
    r"insider\s*tip",
    r"sure\s*shot",
    r"daily\s*\d+%\s*return",
    r"पक्का\s*मुनाफा",
    r"गारंटीड\s*रिटर्न",
    r"पैसा\s*डबल",
    r"खात्रीशीर\s*परतावा",
    r"दुप्पट\s*पैसे",
]


def _t(lang: LanguageCode, hi: str, mr: str, en: str) -> str:
    return {"hi": hi, "mr": mr, "en": en}.get(lang, hi)


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _freshness_label(market_data: dict) -> str:
    status = market_data.get("update_status") or market_data.get("verification_status") or "UNAVAILABLE"
    ts = market_data.get("retrieval_timestamp") or market_data.get("timestamp") or _now_iso()
    return f"{status} ({str(ts)[:19]}Z)"


def agent_1_stock_research(inp: AgentInput) -> AgentOutput:
    lang = inp.language
    ca = inp.company_analysis or {}
    md = inp.market_data or {}

    if inp.asset_type == "stock":
        if ca and ca.get("verification_status") != "DATA_UNAVAILABLE":
            f = ca.get("fundamentals") or {}
            val = ca.get("valuation_analysis") or {}
            cls = ca.get("classification", "DATA UNAVAILABLE")
            price = ca.get("current_price_inr")
            pe = f.get("pe_ratio")
            roe = f.get("roe_pct")
            dte = f.get("debt_to_equity")

            stance = "FAVORABLE"
            if cls == CLASSIFICATION_AVOID:
                stance = "NEGATIVE"
            elif cls in {CLASSIFICATION_HIGH_RISK, CLASSIFICATION_STRONG_EXPENSIVE}:
                stance = "CAUTIOUS"
            elif cls not in {CLASSIFICATION_STRONG_ATTRACTIVE}:
                stance = "CAUTIOUS"

            ev = []
            if price is not None:
                ev.append(EvidenceRef(source=str(ca["provenance"].get("source_url")), metric="Verified Price (INR)", value=f"₹{price}", timestamp=str(ca["provenance"].get("retrieval_timestamp")), status="LIVE"))
            if pe is not None:
                ev.append(EvidenceRef(source="Company Fundamentals", metric="P/E Ratio", value=f"{pe}x", timestamp=_now_iso(), status="LIVE"))
            if roe is not None:
                ev.append(EvidenceRef(source="Company Fundamentals", metric="ROE", value=f"{roe}%", timestamp=_now_iso(), status="LIVE"))
            if dte is not None:
                ev.append(EvidenceRef(source="Balance Sheet", metric="Debt/Equity", value=str(dte), timestamp=_now_iso(), status="LIVE"))

            return AgentOutput(
                agent_id="stock_research",
                agent_number=1,
                agent_name=_t(lang, "शेयर रिसर्च विशेषज्ञ", "शेअर संशोधन तज्ञ", "Stock Research Expert"),
                role="Analyzes verified company business model, ROE, debt, cash flow, intrinsic value, and classification",
                stance=stance,
                confidence=0.86 if ev else 0.45,
                summary=_t(
                    lang,
                    f"{ca.get('company_name')}: वर्गीकरण '{cls}'। कीमत ₹{price}, P/E {pe or 'DATA UNAVAILABLE'}, ROE {roe or 'DATA UNAVAILABLE'}%, D/E {dte if dte is not None else 'DATA UNAVAILABLE'}।",
                    f"{ca.get('company_name')}: वर्गीकरण '{cls}'. किंमत ₹{price}, P/E {pe or 'DATA UNAVAILABLE'}, ROE {roe or 'DATA UNAVAILABLE'}%, D/E {dte if dte is not None else 'DATA UNAVAILABLE'}.",
                    f"{ca.get('company_name')}: Classification '{cls}'. Price ₹{price}, P/E {pe or 'DATA UNAVAILABLE'}, ROE {roe or 'DATA UNAVAILABLE'}%, D/E {dte if dte is not None else 'DATA UNAVAILABLE'}.",
                ),
                detailed_explanation=_t(
                    lang,
                    f"अनुमानित आंतरिक मूल्य: ₹{val.get('intrinsic_value_estimate_inr') or 'DATA UNAVAILABLE'}। पक्ष: {'; '.join(ca.get('supporting_evidence', [])[:2]) or 'N/A'} | सावधानी: {'; '.join(ca.get('opposing_evidence', [])[:2]) or 'N/A'}",
                    f"अंदाजित अंतर्गत मूल्य: ₹{val.get('intrinsic_value_estimate_inr') or 'DATA UNAVAILABLE'}. बाजू: {'; '.join(ca.get('supporting_evidence', [])[:2]) or 'N/A'} | सावधगिरी: {'; '.join(ca.get('opposing_evidence', [])[:2]) or 'N/A'}",
                    f"Intrinsic value estimate: ₹{val.get('intrinsic_value_estimate_inr') or 'DATA UNAVAILABLE'}. Supporting: {'; '.join(ca.get('supporting_evidence', [])[:2]) or 'N/A'} | Risks: {'; '.join(ca.get('opposing_evidence', [])[:2]) or 'N/A'}",
                ),
                evidence=ev,
                data_freshness=f"{ca['provenance'].get('verification_status')} ({ca['provenance'].get('data_date')})",
                limitations=["Promoter pledging and auditor remarks require manual NSE/BSE annual report check (DATA UNAVAILABLE in free feed)."],
                critical_safety_flag=(cls == CLASSIFICATION_AVOID),
                safety_reason=("Company flagged Avoid based on identified red flags." if cls == CLASSIFICATION_AVOID else None),
            )

        status = md.get("update_status", "UNAVAILABLE")
        price = md.get("price_inr")
        if status == "UNAVAILABLE" or price is None:
            return AgentOutput(
                agent_id="stock_research",
                agent_number=1,
                agent_name=_t(lang, "शेयर रिसर्च विशेषज्ञ", "शेअर संशोधन तज्ञ", "Stock Research Expert"),
                role="Analyzes verified company business model, ROE, debt, cash flow, intrinsic value, and classification",
                stance="INSUFFICIENT_DATA",
                confidence=0.20,
                summary=_t(
                    lang,
                    "DATA UNAVAILABLE: इस शेयर का सत्यापित लाइव मूल्य या वित्तीय विवरण उपलब्ध नहीं है।",
                    "DATA UNAVAILABLE: या शेअरची सत्यापित थेट किंमत किंवा आर्थिक माहिती उपलब्ध नाही.",
                    "DATA UNAVAILABLE: Verified live quote and financial statements for this stock could not be retrieved.",
                ),
                detailed_explanation=_t(
                    lang,
                    "बिना सत्यापित कंपनी डेटा के निवेश निर्णय नहीं लिया जा सकता। कोई काल्पनिक डेटा नहीं बनाया गया।",
                    "सत्यापित कंपनी डेटाशिवाय गुंतवणूक निर्णय घेता येत नाही. कोणताही बनावट डेटा तयार केलेला नाही.",
                    "Cannot evaluate a stock without verified official data. No synthetic prices were generated.",
                ),
                evidence=[],
                data_freshness="DATA_UNAVAILABLE",
                limitations=["Live exchange feed unreachable or ticker invalid."],
            )

    return AgentOutput(
        agent_id="stock_research",
        agent_number=1,
        agent_name=_t(lang, "शेयर रिसर्च विशेषज्ञ", "शेअर संशोधन तज्ञ", "Stock Research Expert"),
        role="Analyzes verified company business model, ROE, debt, cash flow, intrinsic value, and classification",
        stance="FAVORABLE",
        confidence=0.72,
        summary=_t(
            lang,
            f"संदर्भ विषय: {inp.symbol_or_topic or 'सामान्य शोध'}। किसी भी शेयर को चुनने से पहले ROE, कर्ज और नकद प्रवाह जांचें।",
            f"संदर्भ विषय: {inp.symbol_or_topic or 'सामान्य संशोधन'}. कोणताही शेअर निवडण्यापूर्वी ROE, कर्ज आणि रोख प्रवाह तपासा.",
            f"Topic: {inp.symbol_or_topic or 'General Research'}. Always verify ROE, low debt, operating cash flow, and valuation margin.",
        ),
        detailed_explanation=_t(
            lang,
            "किसी कंपनी का शोध करने के लिए 'कंपनी और शेयर शोध' में NSE प्रतीक (जैसे TCS.NS, HDFCBANK.NS) डालकर सत्यापित डेटा लोड करें।",
            "कंपनीचे विश्लेषण करण्यासाठी 'शेअर बाजार' विभागात NSE प्रतीक टाकून सत्यापित डेटा मिळवा.",
            "Enter any NSE symbol (e.g., TCS.NS, HDFCBANK.NS) to pull verified multi-year statements and valuation checks.",
        ),
        evidence=[],
        data_freshness=_freshness_label(md),
        limitations=["Non-stock query evaluated against general equity principles."],
    )


def agent_2_capital_protection(inp: AgentInput) -> AgentOutput:
    lang = inp.language
    p = inp.profile_data
    expenses = float(p.get("monthly_expenses_inr") or 0.0)
    emi = float(p.get("loans_emi_monthly_inr") or 0.0)
    efund = float(p.get("emergency_fund_inr") or 0.0)
    debt = float(p.get("total_debt_outstanding_inr") or 0.0)

    if expenses > 0:
        ef_check = check_emergency_fund(expenses, emi, efund)
        has_critical_shortfall = ef_check["status"] == "CRITICAL_SHORTFALL" and inp.asset_type in {"stock", "mutual_fund", "sip"}
        stance = "NEGATIVE" if has_critical_shortfall else ("CAUTIOUS" if ef_check["status"] == "PARTIAL" else "FAVORABLE")
        return AgentOutput(
            agent_id="capital_protection",
            agent_number=2,
            agent_name=_t(lang, "पूंजी सुरक्षा विशेषज्ञ", "भांडवल संरक्षण तज्ञ", "Capital Protection Expert"),
            role="Emergency savings adequacy, debt/EMI stress check, and capital preservation veto",
            stance=stance,
            confidence=0.92,
            summary=_t(
                lang,
                f"इमरजेंसी फंड {ef_check['months_covered']} महीने का खर्च संभाल सकता है (न्यूनतम 6 महीने = ₹{ef_check['recommended_emergency_fund_inr']:,.0f})। कुल कर्ज: ₹{debt:,.0f}।",
                f"आपत्कालीन निधी {ef_check['months_covered']} महिन्यांचा खर्च सांभाळू शकतो (किमान 6 महिने = ₹{ef_check['recommended_emergency_fund_inr']:,.0f}). एकूण कर्ज: ₹{debt:,.0f}.",
                f"Emergency fund covers {ef_check['months_covered']} months of expenses + EMIs (recommended 6 months = ₹{ef_check['recommended_emergency_fund_inr']:,.0f}). Outstanding debt: ₹{debt:,.0f}.",
            ),
            detailed_explanation=_t(
                lang,
                "जब तक 6 महीने का सुरक्षित इमरजेंसी फंड तैयार न हो और महंगे कर्ज (जैसे क्रेडिट कार्ड/पर्सनल लोन) का बोझ कम न हो, तब तक शेयर बाजार में बड़ा जोखिम न लें।",
                "जोवर 6 महिन्यांचा आपत्कालीन निधी तयार होत नाही आणि महागड्या कर्जाचा बोजा कमी होत नाही, तोवर बाजारातील जोखीम टाळा.",
                "Do not risk capital in volatile markets before securing a 6-month emergency fund and managing high-interest debt.",
            ),
            evidence=[
                EvidenceRef(
                    source="Owner Profile + Deterministic Safety Engine",
                    metric="Emergency Buffer & Debt",
                    value=f"{ef_check['months_covered']} months ({ef_check['status']}), Debt ₹{debt:,.0f}",
                    timestamp=_now_iso(),
                    status="ACTUAL_RECORDED",
                )
            ],
            data_freshness="REALTIME_PROFILE",
            limitations=["Verify whether existing liabilities carry >10% interest before allocating surplus."],
            critical_safety_flag=has_critical_shortfall,
            safety_reason="Critical emergency fund shortfall (< 3 months essential expenses + EMIs)." if has_critical_shortfall else None,
        )

    return AgentOutput(
        agent_id="capital_protection",
        agent_number=2,
        agent_name=_t(lang, "पूंजी सुरक्षा विशेषज्ञ", "भांडवल संरक्षण तज्ञ", "Capital Protection Expert"),
        role="Emergency savings adequacy, debt/EMI stress check, and capital preservation veto",
        stance="CAUTIOUS",
        confidence=0.65,
        summary=_t(
            lang,
            "मासिक खर्च और इमरजेंसी फंड डेटा अभी प्रोफ़ाइल में दर्ज नहीं है।",
            "मासिक खर्च आणि आपत्कालीन निधीची माहिती अद्याप प्रोफाइलमध्ये भरलेली नाही.",
            "Monthly expenses and emergency fund are not yet entered in My Financial Profile.",
        ),
        detailed_explanation=_t(
            lang,
            "कृपया 'मेरी वित्तीय प्रोफ़ाइल' में खर्च और इमरजेंसी फंड भरें ताकि सिस्टम आपकी सुरक्षा जांच सके।",
            "कृपया 'माझे आर्थिक प्रोफाइल' मध्ये खर्च आणि आपत्कालीन निधी भरा.",
            "Add monthly expenses and emergency fund in My Financial Profile so capital protection checks can verify safety.",
        ),
        evidence=[],
        data_freshness="PROFILE_INCOMPLETE",
        limitations=["Owner expenses & emergency fund missing."],
    )


def agent_3_future_planning(inp: AgentInput) -> AgentOutput:
    lang = inp.language
    amt = float(inp.proposed_amount_inr or inp.profile_data.get("monthly_investment_capacity_inr") or 5000.0)
    yrs = int(inp.horizon_years or inp.profile_data.get("investment_horizon_years") or 10)
    scen = calculate_sip_scenarios(amt, yrs, base_return_pct=12.0, inflation_pct=6.0)
    bear = scen["scenarios"][0]
    base = scen["scenarios"][2]
    return AgentOutput(
        agent_id="future_planning",
        agent_number=3,
        agent_name=_t(lang, "भविष्य योजना विशेषज्ञ", "भविष्य नियोजन तज्ञ", "Future Planning Expert"),
        role="Multi-scenario deterministic projections, inflation erosion, and possible drawdown loss modeling",
        stance="FAVORABLE" if yrs >= 5 else "CAUTIOUS",
        confidence=0.85,
        summary=_t(
            lang,
            f"₹{amt:,.0f}/माह × {yrs} वर्ष: सामान्य स्थिति (12%) में कर-पश्चात ~₹{base['estimated_post_tax_value_inr']:,.0f}, लेकिन मंदी (6%) में ~₹{bear['estimated_post_tax_value_inr']:,.0f} (आज की कीमत: ₹{base['inflation_adjusted_real_value_inr']:,.0f})।",
            f"₹{amt:,.0f}/महिना × {yrs} वर्षे: सामान्य परिस्थितीत (12%) करानंतर ~₹{base['estimated_post_tax_value_inr']:,.0f}, पण मंदीत (6%) ~₹{bear['estimated_post_tax_value_inr']:,.0f}.",
            f"₹{amt:,.0f}/mo for {yrs}Y: Base (12%) post-tax ~₹{base['estimated_post_tax_value_inr']:,.0f} vs Bear stress (6%) ~₹{bear['estimated_post_tax_value_inr']:,.0f} (Real purchasing power: ₹{base['inflation_adjusted_real_value_inr']:,.0f}).",
        ),
        detailed_explanation=_t(
            lang,
            f"संभावित अस्थायी गिरावट: बाजार में 20% गिरावट आने पर शुरुआती 2 साल के निवेश पर लगभग ₹{scen['possible_loss_awareness']['estimated_interim_20pct_drop_on_2y_corpus_inr']:,.0f} का अस्थायी घाटा दिख सकता है।",
            f"संभाव्य तात्पुरती घसरण: बाजारात 20% घट झाल्यास पहिल्या 2 वर्षांच्या गुंतवणुकीवर सुमारे ₹{scen['possible_loss_awareness']['estimated_interim_20pct_drop_on_2y_corpus_inr']:,.0f} चा तात्पुरता तोटा दिसू शकतो.",
            f"Drawdown awareness: A 20% correction in Year 2 can show ~₹{scen['possible_loss_awareness']['estimated_interim_20pct_drop_on_2y_corpus_inr']:,.0f} interim paper loss.",
        ),
        evidence=[
            EvidenceRef(
                source="Deterministic Multi-Scenario SIP Engine",
                metric="Bear / Base Post-Tax Range",
                value=f"₹{bear['estimated_post_tax_value_inr']:,.0f} – ₹{base['estimated_post_tax_value_inr']:,.0f}",
                timestamp=_now_iso(),
                status="DETERMINISTIC_CALC",
            )
        ],
        data_freshness="DETERMINISTIC_MATH",
        limitations=["All multi-scenario outputs are mathematical illustrations, never guaranteed returns."],
    )


def agent_4_mutual_fund_sip(inp: AgentInput) -> AgentOutput:
    lang = inp.language
    mf = inp.mf_analysis or {}
    yrs = int(inp.horizon_years or inp.profile_data.get("investment_horizon_years") or 5)

    if inp.asset_type == "mutual_fund":
        if not mf or mf.get("verification_status") == "DATA_UNAVAILABLE":
            return AgentOutput(
                agent_id="mutual_fund_sip",
                agent_number=4,
                agent_name=_t(lang, "म्यूचुअल फंड और SIP विशेषज्ञ", "म्युच्युअल फंड आणि SIP तज्ञ", "Mutual Fund & SIP Expert"),
                role="Evaluates AMFI plan type (Direct/Regular), Sharpe ratio, max drawdown, and category fit",
                stance="INSUFFICIENT_DATA",
                confidence=0.25,
                summary=_t(lang, "DATA UNAVAILABLE: इस म्यूचुअल फंड का सत्यापित AMFI डेटा उपलब्ध नहीं हुआ।", "DATA UNAVAILABLE: या म्युच्युअल फंडाचा सत्यापित AMFI डेटा मिळाला नाही.", "DATA UNAVAILABLE: Verified AMFI/MFapi scheme history could not be loaded."),
                detailed_explanation=_t(lang, "वैध AMFI स्कीम कोड के साथ पुनः खोजें।", "वैध AMFI स्कीम कोडसह पुन्हा शोधा.", "Search with a valid AMFI scheme code to evaluate NAV history and risk metrics."),
                evidence=[],
                data_freshness="DATA_UNAVAILABLE",
                limitations=["AMFI historical API unreachable or invalid scheme code."],
            )
        ret = mf.get("returns") or {}
        risk = mf.get("risk_metrics") or {}
        plan = mf.get("plan_type", "UNKNOWN")
        sharpe = risk.get("sharpe_ratio")
        dd = risk.get("max_drawdown_pct")
        stance = "CAUTIOUS" if (plan == "Regular" or (sharpe is not None and sharpe < 0.3) or yrs < 5) else "FAVORABLE"
        return AgentOutput(
            agent_id="mutual_fund_sip",
            agent_number=4,
            agent_name=_t(lang, "म्यूचुअल फंड और SIP विशेषज्ञ", "म्युच्युअल फंड आणि SIP तज्ञ", "Mutual Fund & SIP Expert"),
            role="Evaluates AMFI plan type (Direct/Regular), Sharpe ratio, max drawdown, and category fit",
            stance=stance,
            confidence=0.87,
            summary=_t(
                lang,
                f"{mf.get('scheme_name')}: प्लान={plan}, 3Y={ret.get('cagr_3y_pct') or 'N/A'}%, 5Y={ret.get('cagr_5y_pct') or 'N/A'}%, Sharpe={sharpe or 'N/A'}, MaxDD={dd or 'N/A'}%।",
                f"{mf.get('scheme_name')}: प्लॅन={plan}, 3Y={ret.get('cagr_3y_pct') or 'N/A'}%, 5Y={ret.get('cagr_5y_pct') or 'N/A'}%, Sharpe={sharpe or 'N/A'}, MaxDD={dd or 'N/A'}%.",
                f"{mf.get('scheme_name')}: Plan={plan}, 3Y={ret.get('cagr_3y_pct') or 'N/A'}%, 5Y={ret.get('cagr_5y_pct') or 'N/A'}%, Sharpe={sharpe or 'N/A'}, Max Drawdown={dd or 'N/A'}%.",
            ),
            detailed_explanation=_t(
                lang,
                "केवल पिछले रिटर्न देखकर फंड न चुनें। Direct-Growth विकल्प चुनें और खर्च अनुपात (Expense Ratio) व पोर्टफोलियो होल्डिंग्स AMC फैक्टशीट से जांचें।",
                "फक्त मागील परतावा पाहून फंड निवडू नका. Direct-Growth निवडा आणि Expense Ratio व होल्डिंग्स AMC फॅक्टशीटमधून तपासा.",
                "Never select a fund based solely on trailing returns. Prefer Direct-Growth and verify Expense Ratio & holdings on the AMC factsheet.",
            ),
            evidence=[
                EvidenceRef(
                    source=str(mf["provenance"].get("source_url")),
                    metric="Verified AMFI Risk & Return",
                    value=f"NAV ₹{mf.get('nav_inr')} | Sharpe {sharpe} | MaxDD {dd}%",
                    timestamp=str(mf["provenance"].get("retrieval_timestamp")),
                    status="LIVE",
                )
            ],
            data_freshness=f"AMFI_VERIFIED ({mf.get('nav_date')})",
            limitations=["Expense ratio, exit load, and stock-level holdings are marked DATA UNAVAILABLE unless ingested from AMC factsheets."],
        )

    stance = "FAVORABLE" if yrs >= 5 else "CAUTIOUS"
    return AgentOutput(
        agent_id="mutual_fund_sip",
        agent_number=4,
        agent_name=_t(lang, "म्यूचुअल फंड और SIP विशेषज्ञ", "म्युच्युअल फंड आणि SIP तज्ञ", "Mutual Fund & SIP Expert"),
        role="Evaluates AMFI plan type (Direct/Regular), Sharpe ratio, max drawdown, and category fit",
        stance=stance,
        confidence=0.82,
        summary=_t(
            lang,
            "नए निवेशकों के लिए कम खर्च वाला Direct Nifty 50 Index या Flexi-Cap SIP (5+ साल के लिए) सबसे सरल और विविधतापूर्ण विकल्प होता है।",
            "नवीन गुंतवणूकदारांसाठी कमी खर्चाचा Direct Nifty 50 Index किंवा Flexi-Cap SIP (5+ वर्षांसाठी) हा सर्वात सोपा आणि सुरक्षित पर्याय आहे.",
            "For beginners with 5+ year horizons, low-cost Direct Nifty 50 Index or Flexi-Cap SIPs provide broad diversification.",
        ),
        detailed_explanation=_t(
            lang,
            "यदि आपका लक्ष्य 3 साल से कम है तो इक्विटी फंड से बचें और Liquid/Short-Duration Debt विकल्प देखें।",
            "तुमचे ध्येय 3 वर्षांपेक्षा कमी असल्यास इक्विटी फंड टाळा आणि Liquid/Short-Duration Debt पर्याय पहा.",
            "For goals under 3 years, avoid equity volatility and look at Liquid/Short-Duration Debt options.",
        ),
        evidence=[],
        data_freshness="REGULATORY_RULE_GUIDANCE",
        limitations=["Check live AMFI scheme details in Mutual Funds tab before investing."],
    )


def agent_5_economy_macro(inp: AgentInput) -> AgentOutput:
    lang = inp.language
    ind = inp.macro_data.get("indicators", {})
    repo = ind.get("rbi_repo_rate_pct", 6.5)
    cpi = ind.get("india_cpi_inflation_pct", 5.2)
    return AgentOutput(
        agent_id="economy_macro",
        agent_number=5,
        agent_name=_t(lang, "भारतीय और वैश्विक अर्थव्यवस्था विशेषज्ञ", "भारतीय आणि जागतिक अर्थव्यवस्था तज्ञ", "Indian & Global Economy Expert"),
        role="RBI rate cycle, inflation drag, and macro context",
        stance="FAVORABLE",
        confidence=0.75,
        summary=_t(
            lang,
            f"संदर्भ RBI रेपो दर {repo}% और भारत CPI महंगाई ~{cpi}% है। केवल बचत खाते (3%) में लंबे समय तक पैसा रखने से वास्तविक मूल्य घटता है।",
            f"संदर्भ RBI रेपो दर {repo}% आणि भारत CPI महागाई ~{cpi}% आहे. फक्त बचत खात्यात (3%) दीर्घकाळ पैसे ठेवल्याने मूल्य घटते.",
            f"Reference RBI Repo Rate {repo}% and India CPI ~{cpi}%. Long-term idle cash at 3% loses purchasing power after inflation.",
        ),
        detailed_explanation=_t(
            lang,
            "महंगाई को हराने के लिए समय-अवधि के अनुसार डेट (FD/बॉन्ड) और इक्विटी का संतुलन जरूरी है। आधिकारिक आंकड़े rbi.org.in पर देखें।",
            "महागाईवर मात करण्यासाठी कालावधीनुसार डेट आणि इक्विटीचे संतुलन आवश्यक आहे. अधिकृत आकडे rbi.org.in वर पहा.",
            "Balancing fixed-income and long-term equity according to goal horizon helps outpace inflation. Verify policy updates on rbi.org.in.",
        ),
        evidence=[
            EvidenceRef(
                source=inp.macro_data.get("source_url", "https://www.rbi.org.in"),
                metric="RBI Repo / India CPI Benchmark",
                value=f"{repo}% / {cpi}%",
                timestamp=_now_iso(),
                status=inp.macro_data.get("update_status", "REFERENCE_BENCHMARK"),
            )
        ],
        data_freshness="REFERENCE_BENCHMARK",
        limitations=["Verify live RBI Monetary Policy updates on rbi.org.in."],
    )


def agent_6_fraud_verification(inp: AgentInput) -> AgentOutput:
    lang = inp.language
    text_to_scan = f"{inp.query} {inp.scam_check_text} {inp.symbol_or_topic}".lower()
    matched_flags = [pat for pat in SCAM_RED_FLAGS if re.search(pat, text_to_scan)]
    ca_flags = (inp.company_analysis or {}).get("red_flags") or []

    if matched_flags:
        return AgentOutput(
            agent_id="fraud_verification",
            agent_number=6,
            agent_name=_t(lang, "डेटा सत्यापन और धोखाधड़ी विशेषज्ञ", "डेटा पडताळणी आणि फसवणूक प्रतिबंध तज्ञ", "Data Verification & Fraud Detection Expert"),
            role="Scam detection, provenance verification, and SEBI compliance checks",
            stance="NEGATIVE",
            confidence=0.97,
            summary=_t(
                lang,
                "खतरा चेतावनी! 'गारंटीड रिटर्न', 'पैसा डबल' या Telegram/WhatsApp टिप जैसे धोखाधड़ी संकेत मिले हैं। तुरंत बचें!",
                "धोका इशारा! 'खात्रीशीर परतावा', 'पैसे दुप्पट' किंवा Telegram/WhatsApp टिप सारखे फसवणुकीचे संकेत आढळले आहेत.",
                "SCAM ALERT! Detected guaranteed-return / double-money / unverified tip red flags. Avoid immediately.",
            ),
            detailed_explanation=_t(
                lang,
                "SEBI नियमों के अनुसार बाजार-आधारित निवेश में कोई गारंटीड मुनाफा नहीं दे सकता। पंजीकरण sebi.gov.in पर जांचें।",
                "SEBI नियमांनुसार कोणीही खात्रीशीर नफ्याची हमी देऊ शकत नाही. नोंदणी sebi.gov.in वर तपासा.",
                "Under SEBI rules, no genuine intermediary promises guaranteed equity returns. Verify intermediaries on sebi.gov.in.",
            ),
            evidence=[
                EvidenceRef(source="Fraud Pattern Scanner", metric="Red Flags Matched", value=f"{len(matched_flags)}", timestamp=_now_iso(), status="DETERMINISTIC_CALC")
            ],
            data_freshness="REALTIME_SCAN",
            limitations=["Always verify intermediary registration ID on sebi.gov.in."],
            critical_safety_flag=True,
            safety_reason="Potential financial fraud / guaranteed-return or unverified tip red flags detected.",
        )

    if len(ca_flags) >= 2:
        return AgentOutput(
            agent_id="fraud_verification",
            agent_number=6,
            agent_name=_t(lang, "डेटा सत्यापन और धोखाधड़ी विशेषज्ञ", "डेटा पडताळणी आणि फसवणूक प्रतिबंध तज्ञ", "Data Verification & Fraud Detection Expert"),
            role="Scam detection, provenance verification, and SEBI compliance checks",
            stance="NEGATIVE",
            confidence=0.90,
            summary=_t(
                lang,
                f"कंपनी में गंभीर वित्तीय लाल झंडे मिले हैं: {'; '.join(ca_flags[:2])}",
                f"कंपनीमध्ये गंभीर आर्थिक धोके आढळले आहेत: {'; '.join(ca_flags[:2])}",
                f"Serious financial red flags detected in company filings: {'; '.join(ca_flags[:2])}",
            ),
            detailed_explanation=_t(
                lang,
                "अत्यधिक कर्ज और नकारात्मक नकद प्रवाह पूंजी के लिए गंभीर खतरा होते हैं।",
                "अतिरिक्त कर्ज आणि नकारात्मक रोख प्रवाह हे भांडवलासाठी गंभीर धोके असतात.",
                "Combining high leverage with negative cash flow or losses poses severe capital-loss risk.",
            ),
            evidence=[],
            data_freshness="VERIFIED_FILING_SCAN",
            limitations=["Auditor qualifications & pledging must also be checked on NSE/BSE."],
            critical_safety_flag=True,
            safety_reason=f"Fundamental red flags: {'; '.join(ca_flags[:2])}",
        )

    return AgentOutput(
        agent_id="fraud_verification",
        agent_number=6,
        agent_name=_t(lang, "डेटा सत्यापन और धोखाधड़ी विशेषज्ञ", "डेटा पडताळणी आणि फसवणूक प्रतिबंध तज्ञ", "Data Verification & Fraud Detection Expert"),
        role="Scam detection, provenance verification, and SEBI compliance checks",
        stance="FAVORABLE",
        confidence=0.82,
        summary=_t(
            lang,
            "कोई घोटाला संकेत नहीं मिला। फिर भी निवेश से पहले आधिकारिक SEBI/NSE/BSE/AMFI पोर्टल से सत्यापन करें।",
            "कोणताही फसवणुकीचा संकेत आढळला नाही. तरीही गुंतवणुकीपूर्वी अधिकृत SEBI/NSE/BSE/AMFI वरून खात्री करा.",
            "No overt scam patterns found. Still verify intermediary registration on SEBI/AMFI and check annual report disclosures.",
        ),
        detailed_explanation=_t(
            lang,
            "अनजान APK ऐप्स या निजी बैंक/UPI खातों में कभी पैसे न भेजें।",
            "अनोळखी APK अ‍ॅप्स किंवा वैयक्तिक बँक खात्यात कधीही पैसे पाठवू नका.",
            "Never transfer money via unknown APK apps or personal UPI/bank accounts.",
        ),
        evidence=[],
        data_freshness="REALTIME_SCAN",
        limitations=["Automated checks cannot verify off-platform promoter pledging or unpublished legal notices."],
    )


def agent_7_tax_planning(inp: AgentInput) -> AgentOutput:
    lang = inp.language
    yrs = int(inp.horizon_years or inp.profile_data.get("investment_horizon_years") or 3)
    sample_tax = estimate_indian_tax(
        asset_type=inp.asset_type if inp.asset_type in {"stock", "mutual_fund", "gold", "fd"} else "equity",
        gain_inr=100_000.0,
        holding_months=yrs * 12,
    )
    return AgentOutput(
        agent_id="tax_planning",
        agent_number=7,
        agent_name=_t(lang, "टैक्स और वित्तीय योजना विशेषज्ञ", "कर आणि आर्थिक नियोजन तज्ञ", "Tax & Financial Planning Expert"),
        role="Indian STCG/LTCG capital gains tax impact and holding-period efficiency",
        stance="FAVORABLE" if yrs >= 1 else "CAUTIOUS",
        confidence=0.80,
        summary=_t(
            lang,
            f"अनुमानित कर श्रेणी ({yrs}Y अवधि पर ₹1L लाभ): {sample_tax['tax_category']} -> कर ₹{sample_tax['total_estimated_tax_inr']:,.0f}।",
            f"अंदाजित कर श्रेणी ({yrs}Y कालावधीत ₹1L नफा): {sample_tax['tax_category']} -> कर ₹{sample_tax['total_estimated_tax_inr']:,.0f}.",
            f"Estimated tax category ({yrs}Y hold on ₹1L gain): {sample_tax['tax_category']} -> Est. tax ₹{sample_tax['total_estimated_tax_inr']:,.0f}.",
        ),
        detailed_explanation=_t(
            lang,
            "इक्विटी को 12 महीने से अधिक रखने पर सालाना ₹1.25 लाख तक LTCG छूट मिलती है; जल्दी बेचने पर 20% STCG + 4% सेस लगता है।",
            "इक्विटी 12 महिन्यांपेक्षा जास्त ठेवल्यास वार्षिक ₹1.25 लाख LTCG सूट मिळते; लवकर विकल्यास 20% STCG + 4% सेस लागतो.",
            "Holding equity > 12 months unlocks ₹1.25L annual LTCG exemption (12.5% above); selling < 12 months triggers 20% STCG + 4% cess.",
        ),
        evidence=[
            EvidenceRef(
                source="Deterministic Indian Tax Engine",
                metric="Sample ₹1,00,000 Gain Tax",
                value=f"₹{sample_tax['total_estimated_tax_inr']:,.0f} ({sample_tax['tax_category']})",
                timestamp=_now_iso(),
                status="DETERMINISTIC_CALC",
            )
        ],
        data_freshness="TAX_RULE_ESTIMATE",
        limitations=["Educational estimate only; confirm filing rules with a Chartered Accountant."],
    )


def agent_8_investor_psychology(inp: AgentInput) -> AgentOutput:
    lang = inp.language
    q = inp.query.lower()
    impulsive = any(w in q for w in ["today", "urgent", "crash", "falling", "panic", "fomo", "आज", "डर", "गिर", "पडत"])
    return AgentOutput(
        agent_id="investor_psychology",
        agent_number=8,
        agent_name=_t(lang, "निवेशक मनोविज्ञान विशेषज्ञ", "गुंतवणूकदार मानसशास्त्र तज्ञ", "Investor Psychology Expert"),
        role="Prevents FOMO, panic selling, and price-chasing behavior",
        stance="CAUTIOUS" if impulsive else "FAVORABLE",
        confidence=0.84,
        summary=_t(
            lang,
            "केवल कीमत बढ़ते देखकर खरीदना (FOMO) या गिरते देखकर डर से बेचना (Panic) सबसे बड़ी गलती होती है—नियम और लक्ष्य पर टिके रहें।",
            "फक्त किंमत वाढते म्हणून खरेदी करणे किंवा पडते म्हणून घाबरून विकणे ही मोठी चूक असते—नियोजित ध्येयावर ठाम राहा.",
            "Chasing rising prices (FOMO) or panic-selling in drops destroys beginner wealth—follow written goals and patience.",
        ),
        detailed_explanation=_t(
            lang,
            "किसी भी बड़े फैसले से पहले 24 घंटे रुकें और जांचें कि क्या यह निर्णय भावनात्मक है या तथ्यों पर आधारित।",
            "कोणत्याही मोठ्या निर्णयापूर्वी 24 तास थांबा आणि हा निर्णय भावनिक आहे की पुराव्यावर आधारित ते तपासा.",
            "Pause 24 hours before acting and ensure your decision is backed by verified fundamentals rather than market noise.",
        ),
        evidence=[],
        data_freshness="BEHAVIORAL_FRAMEWORK",
        limitations=["Behavioral discipline depends on investor adherence during volatility."],
    )


def agent_9_portfolio_management(inp: AgentInput) -> AgentOutput:
    lang = inp.language
    holdings = inp.portfolio_holdings
    alloc = calculate_asset_allocation(holdings)
    overlap = detect_portfolio_overlap(holdings)

    if not holdings:
        return AgentOutput(
            agent_id="portfolio_management",
            agent_number=9,
            agent_name=_t(lang, "पोर्टफोलियो प्रबंधन विशेषज्ञ", "पोर्टफोलिओ व्यवस्थापन तज्ञ", "Portfolio Management Expert"),
            role="Diversification, concentration limit, and overlap control",
            stance="CAUTIOUS",
            confidence=0.72,
            summary=_t(
                lang,
                "आपका पोर्टफोलियो अभी खाली है। किसी एक शेयर में कुल पूंजी का 10%–15% से अधिक कभी न लगाएं।",
                "तुमचा पोर्टफोलिओ सध्या रिकामा आहे. कोणत्याही एका शेअरमध्ये एकूण भांडवलाच्या 10%–15% पेक्षा जास्त गुंतवू नका.",
                "Your recorded portfolio is empty. Never concentrate more than 10%–15% into a single stock; diversify across equity, gold, and debt.",
            ),
            detailed_explanation=_t(
                lang,
                "विविधता (Diversification) का अर्थ है कि एक कंपनी के खराब प्रदर्शन से आपका पूरा भविष्य न बिगड़े।",
                "विविधतेचा (Diversification) अर्थ असा की एका कंपनीच्या घसरणीमुळे तुमचे संपूर्ण भांडवल धोक्यात येऊ नये.",
                "Diversification ensures no single company failure derails your long-term financial goals.",
            ),
            evidence=[],
            data_freshness="REALTIME_PORTFOLIO",
            limitations=["Record existing investments in Portfolio to compute exact concentration and overlap."],
        )

    conc = alloc.get("concentration_warning", False)
    ov_risk = overlap.get("overlap_risk", "LOW")
    stance = "CAUTIOUS" if (conc or ov_risk == "HIGH") else "FAVORABLE"
    return AgentOutput(
        agent_id="portfolio_management",
        agent_number=9,
        agent_name=_t(lang, "पोर्टफोलियो प्रबंधन विशेषज्ञ", "पोर्टफोलिओ व्यवस्थापन तज्ञ", "Portfolio Management Expert"),
        role="Diversification, concentration limit, and overlap control",
        stance=stance,
        confidence=0.88,
        summary=_t(
            lang,
            f"दर्ज पोर्टफोलियो ₹{alloc['total_current_value_inr']:,.0f}। ओवरलैप जोखिम: {ov_risk}। अधिकतम श्रेणी हिस्सा: {alloc.get('max_category_weight_pct', 0)}%।",
            f"नोंदवलेला पोर्टफोलिओ ₹{alloc['total_current_value_inr']:,.0f}. ओव्हरलॅप धोका: {ov_risk}. कमाल श्रेणी वाटा: {alloc.get('max_category_weight_pct', 0)}%.",
            f"Recorded portfolio ₹{alloc['total_current_value_inr']:,.0f}. Overlap risk: {ov_risk}. Max category weight: {alloc.get('max_category_weight_pct', 0)}%.",
        ),
        detailed_explanation=_t(
            lang,
            "एक जैसी कई स्कीम या एक ही सेक्टर के शेयर इकट्ठा करने से असली विविधता नहीं मिलती।",
            "एकाच प्रकारच्या अनेक योजना किंवा एकाच क्षेत्रातील शेअर्स घेतल्याने खरी विविधता मिळत नाही.",
            "Avoid owning overlapping funds or excessive concentration in a single sector or asset class.",
        ),
        evidence=[
            EvidenceRef(
                source="Portfolio Allocation & Overlap Engine",
                metric="Concentration & Overlap",
                value=f"MaxWeight={alloc.get('max_category_weight_pct', 0)}%, Overlap={ov_risk}",
                timestamp=_now_iso(),
                status="ACTUAL_RECORDED",
            )
        ],
        data_freshness="REALTIME_PORTFOLIO",
        limitations=["Mutual fund overlap uses category constituent benchmarks when AMC monthly holdings are unavailable."],
    )


def agent_10_second_opinion(inp: AgentInput, prior_outputs: list[AgentOutput]) -> AgentOutput:
    lang = inp.language
    neg_count = sum(1 for a in prior_outputs if a.stance == "NEGATIVE" or a.critical_safety_flag)
    cautious_count = sum(1 for a in prior_outputs if a.stance == "CAUTIOUS")
    insuff_count = sum(1 for a in prior_outputs if a.stance == "INSUFFICIENT_DATA")

    if neg_count > 0:
        stance = "NEGATIVE"
    elif insuff_count > 0 or cautious_count >= 3:
        stance = "CAUTIOUS"
    else:
        stance = "FAVORABLE"

    return AgentOutput(
        agent_id="second_opinion",
        agent_number=10,
        agent_name=_t(lang, "स्वतंत्र द्वितीय राय विशेषज्ञ", "स्वतंत्र दुसरे मत तज्ञ", "Independent Second Opinion Expert"),
        role="Adversarial check challenging blind spots, unverified disclosures, and downside risk",
        stance=stance,
        confidence=0.88,
        summary=_t(
            lang,
            f"स्वतंत्र ऑडिट: {neg_count} गंभीर चेतावनी, {cautious_count} सतर्कता, {insuff_count} डेटा अंतर। किसी भी निर्णय में पक्ष और विपक्ष दोनों देखें।",
            f"स्वतंत्र तपासणी: {neg_count} गंभीर इशारे, {cautious_count} सावधगिरी, {insuff_count} डेटा कमतरता. प्रत्येक निर्णयात दोन्ही बाजू पहा.",
            f"Independent audit: {neg_count} critical flags, {cautious_count} caution signals, {insuff_count} data gaps. Always weigh opposing evidence first.",
        ),
        detailed_explanation=_t(
            lang,
            "दूसरी राय हमेशा पूछती है: 'यदि अगले 1 साल में बाजार 25% गिर जाए या कोई छिपी देनदारी सामने आए तो क्या मेरा परिवार सुरक्षित रहेगा?'",
            "दुसरे मत नेहमी विचारते: 'जर पुढच्या वर्षी बाजार 25% घसरला तर माझे कुटुंब आर्थिकदृष्ट्या सुरक्षित राहील का?'",
            "The Second Opinion challenges optimistic bias and asks whether your finances survive a 25% drawdown plus unverified governance gaps.",
        ),
        evidence=[
            EvidenceRef(
                source="Cross-Agent Adversarial Audit",
                metric="Stance Distribution",
                value=f"NEG={neg_count}, CAUT={cautious_count}, INSUFF={insuff_count}",
                timestamp=_now_iso(),
                status="DETERMINISTIC_CALC",
            )
        ],
        data_freshness="SYNTHESIS_REALTIME",
        limitations=["Does not replace SEBI-registered financial planning advice for complex estates."],
    )


SPECIALIST_PIPELINE: list[Callable[[AgentInput], AgentOutput]] = [
    agent_1_stock_research,
    agent_2_capital_protection,
    agent_3_future_planning,
    agent_4_mutual_fund_sip,
    agent_5_economy_macro,
    agent_6_fraud_verification,
    agent_7_tax_planning,
    agent_8_investor_psychology,
    agent_9_portfolio_management,
]


def run_all_agents(inp: AgentInput) -> list[AgentOutput]:
    outputs: list[AgentOutput] = []
    for fn in SPECIALIST_PIPELINE:
        try:
            outputs.append(fn(inp))
        except Exception as exc:
            outputs.append(
                AgentOutput(
                    agent_id=fn.__name__,
                    agent_number=len(outputs) + 1,
                    agent_name=fn.__name__,
                    role="Specialist Analysis",
                    stance="INSUFFICIENT_DATA",
                    confidence=0.0,
                    summary="Agent isolated an internal error.",
                    detailed_explanation=str(exc),
                    data_freshness="ERROR",
                    error=str(exc),
                )
            )
    outputs.append(agent_10_second_opinion(inp, outputs))
    return outputs
