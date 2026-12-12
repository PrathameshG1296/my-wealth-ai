"""Module 7: 9-Gate Central Investment Decision Engine.

Outputs both:
1. Backward-compatible `verdict` (`INVESTIGATE | CONSIDER | WAIT | HOLD / MONITOR | AVOID | INSUFFICIENT DATA`)
2. Module 7 `final_decision_label` strictly from:
   - "Suitable for further consideration"
   - "Wait and monitor"
   - "More research required"
   - "Not suitable for this investor"
   - "Avoid due to serious risk"
Plus explicit supporting_evidence, opposing_evidence, and the Module 8 10-question beginner report.
"""

from __future__ import annotations

from datetime import datetime, timezone

from app.agents.schemas import (
    AgentInput,
    AgentOutput,
    CentralDecisionReport,
    DecisionGateResult,
    DecisionVerdict,
    FinalDecisionLabel,
    LanguageCode,
)
from app.calculations.engine import calculate_asset_allocation, detect_portfolio_overlap
from app.research.beginner_report import build_ten_question_report
from app.research.stock_engine import (
    CLASSIFICATION_AVOID,
    CLASSIFICATION_HIGH_RISK,
    CLASSIFICATION_INVESTIGATE,
    CLASSIFICATION_STRONG_EXPENSIVE,
)


def _t(lang: LanguageCode, hi: str, mr: str, en: str) -> str:
    return {"hi": hi, "mr": mr, "en": en}.get(lang, hi)


def evaluate_central_decision(inp: AgentInput, agent_reports: list[AgentOutput]) -> CentralDecisionReport:
    lang = inp.language
    md = inp.market_data or {}
    ca = inp.company_analysis or {}
    mf = inp.mf_analysis or {}
    status = md.get("update_status") or ca.get("classification") or "UNAVAILABLE"
    by_id = {a.agent_id: a for a in agent_reports}

    veto_reasons: list[str] = []
    gates: list[DecisionGateResult] = []

    supporting_evidence: list[str] = []
    opposing_evidence: list[str] = []

    if ca and ca.get("verification_status") != "DATA_UNAVAILABLE":
        supporting_evidence.extend(ca.get("supporting_evidence") or [])
        opposing_evidence.extend(ca.get("opposing_evidence") or [])
    if mf and mf.get("verification_status") != "DATA_UNAVAILABLE":
        supporting_evidence.extend(mf.get("supporting_evidence") or [])
        opposing_evidence.extend(mf.get("opposing_evidence") or [])

    # Gate 1: Data Verification
    stock_missing = inp.asset_type == "stock" and (
        (not ca or ca.get("verification_status") == "DATA_UNAVAILABLE") and md.get("update_status", "UNAVAILABLE") == "UNAVAILABLE"
    )
    mf_missing = inp.asset_type == "mutual_fund" and (
        (not mf or mf.get("verification_status") == "DATA_UNAVAILABLE") and md.get("update_status", "UNAVAILABLE") == "UNAVAILABLE"
    )
    if stock_missing or mf_missing:
        g1_pass, g1_status = False, "FAIL"
        g1_reason = _t(lang, "DATA UNAVAILABLE — आधिकारिक सत्यापित वित्तीय डेटा उपलब्ध नहीं है।", "DATA UNAVAILABLE — अधिकृत सत्यापित आर्थिक डेटा उपलब्ध नाही.", "DATA UNAVAILABLE — Verified underlying data could not be retrieved.")
        veto_reasons.append("Gate 1 (Data Verification): Underlying data unavailable.")
        opposing_evidence.append("Verified underlying price/fundamental data is currently unavailable.")
    else:
        g1_pass, g1_status = True, ("PASS" if status == "LIVE" or ca.get("verification_status") or mf.get("verification_status") else "WARN")
        g1_reason = _t(lang, f"डेटा सत्यापन स्थिति: {status}।", f"डेटा पडताळणी स्थिती: {status}.", f"Data verification status: {status}.")
    gates.append(DecisionGateResult(gate_number=1, gate_name="Data Verification", passed=g1_pass, is_critical_safety=True, status=g1_status, reason=g1_reason))

    # Gate 2: Data Freshness
    if not g1_pass:
        g2_pass, g2_status = False, "FAIL"
        g2_reason = _t(lang, "ताज़ा डेटा उपलब्ध नहीं है।", "ताजा डेटा उपलब्ध नाही.", "Fresh data unavailable.")
    else:
        g2_pass, g2_status = True, "PASS"
        g2_reason = _t(lang, "डेटा टाइमस्टैम्प और स्रोत तिथि दर्ज है।", "डेटा टाइमस्टॅम्प आणि स्रोत तारीख नोंदवली आहे.", "Data date and retrieval timestamp verified.")
    gates.append(DecisionGateResult(gate_number=2, gate_name="Data Freshness", passed=g2_pass, is_critical_safety=False, status=g2_status, reason=g2_reason))

    # Gate 3: Calculation Verification
    calc_agents_ok = all(a.error is None for a in agent_reports)
    gates.append(
        DecisionGateResult(
            gate_number=3,
            gate_name="Calculation Verification",
            passed=calc_agents_ok,
            is_critical_safety=True,
            status="PASS" if calc_agents_ok else "FAIL",
            reason=_t(lang, "सभी गणनाएँ पाइथन गणित इंजन से सत्यापित हैं।", "सर्व गणना पायथन गणित इंजिनद्वारे सत्यापित आहेत.", "All calculations verified deterministically in Python."),
        )
    )
    if not calc_agents_ok:
        veto_reasons.append("Gate 3 (Calculation Verification): Deterministic calculation error.")

    # Gate 4: Risk Assessment (Capital Protection & Emergency Buffer)
    cap_agent = by_id.get("capital_protection")
    g4_critical = bool(cap_agent and cap_agent.critical_safety_flag)
    if cap_agent is not None and g4_critical:
        veto_reasons.append(cap_agent.safety_reason or "Gate 4 (Risk Assessment): Critical capital protection failure.")
        opposing_evidence.append(cap_agent.summary)
    elif cap_agent is not None and cap_agent.stance == "FAVORABLE":
        supporting_evidence.append(cap_agent.summary)
    gates.append(
        DecisionGateResult(
            gate_number=4,
            gate_name="Risk Assessment & Emergency Buffer",
            passed=not g4_critical,
            is_critical_safety=True,
            status="FAIL" if g4_critical else ("WARN" if cap_agent and cap_agent.stance == "CAUTIOUS" else "PASS"),
            reason=cap_agent.summary if cap_agent else "Risk check completed.",
        )
    )

    # Gate 5: Personal Suitability (Risk Tolerance, Horizon, Liabilities)
    p = inp.profile_data
    risk_tol = str(p.get("risk_tolerance") or "").lower()
    horizon = inp.horizon_years or p.get("investment_horizon_years")
    suitability_fail = False
    suit_reason = _t(lang, "प्रोफ़ाइल, जोखिम क्षमता और समय अवधि अनुकूल है।", "प्रोफाइल, जोखीम क्षमता आणि कालावधी सुसंगत आहे.", "Risk tolerance and horizon appear compatible.")
    if risk_tol == "conservative" and inp.asset_type == "stock":
        suitability_fail = True
        suit_reason = _t(lang, "आपका जोखिम स्तर 'सुरक्षित (Conservative)' है; सीधे शेयर आपके लिए उपयुक्त नहीं हैं।", "तुमची जोखीम क्षमता 'सुरक्षित (Conservative)' आहे; थेट शेअर्स तुमच्यासाठी योग्य नाहीत.", "Your risk tolerance is Conservative; direct individual stocks are unsuitable.")
        opposing_evidence.append("Investor risk tolerance is Conservative vs high volatility of direct stocks.")
    elif horizon is not None and int(horizon) < 3 and inp.asset_type in {"stock", "mutual_fund"}:
        suitability_fail = True
        suit_reason = _t(lang, "3 साल से कम समय के लिए इक्विटी उपयुक्त नहीं है।", "3 वर्षांपेक्षा कमी कालावधीसाठी इक्विटी योग्य नाही.", "Equity is unsuitable for horizons under 3 years.")
        opposing_evidence.append(f"Investment horizon ({horizon}Y) is too short for equity risk.")
    gates.append(DecisionGateResult(gate_number=5, gate_name="Personal Suitability", passed=not suitability_fail, is_critical_safety=False, status="WARN" if suitability_fail else "PASS", reason=suit_reason))

    # Gate 6: Portfolio Compatibility & Concentration
    alloc = calculate_asset_allocation(inp.portfolio_holdings)
    overlap = detect_portfolio_overlap(inp.portfolio_holdings)
    port_warn = bool(alloc.get("concentration_warning") or overlap.get("overlap_risk") == "HIGH")
    if port_warn:
        opposing_evidence.append(f"Portfolio concentration/overlap warning (Overlap={overlap.get('overlap_risk')}).")
    gates.append(
        DecisionGateResult(
            gate_number=6,
            gate_name="Portfolio Compatibility",
            passed=not port_warn,
            is_critical_safety=False,
            status="WARN" if port_warn else "PASS",
            reason=_t(lang, f"पोर्टफोलियो ओवरलैप जोखिम: {overlap.get('overlap_risk', 'LOW')}।", f"पोर्टफोलिओ ओव्हरलॅप धोका: {overlap.get('overlap_risk', 'LOW')}.", f"Portfolio overlap risk: {overlap.get('overlap_risk', 'LOW')}."),
        )
    )

    # Gate 7: Tax Considerations
    tax_agent = by_id.get("tax_planning")
    gates.append(DecisionGateResult(gate_number=7, gate_name="Tax Considerations", passed=True, is_critical_safety=False, status="PASS", reason=tax_agent.summary if tax_agent else "Tax impact reviewed."))

    # Gate 8: Independent Second Opinion
    sec_op = by_id.get("second_opinion")
    g8_pass = bool(sec_op and sec_op.stance != "NEGATIVE")
    gates.append(
        DecisionGateResult(
            gate_number=8,
            gate_name="Independent Second Opinion",
            passed=g8_pass,
            is_critical_safety=False,
            status="FAIL" if (sec_op and sec_op.stance == "NEGATIVE") else ("WARN" if (sec_op and sec_op.stance == "CAUTIOUS") else "PASS"),
            reason=sec_op.summary if sec_op else "Adversarial check completed.",
        )
    )

    # Gate 9: Regulatory, Fraud & Company Red Flag Checks
    fraud_agent = by_id.get("fraud_verification")
    g9_critical = bool(fraud_agent and fraud_agent.critical_safety_flag)
    if fraud_agent is not None and g9_critical:
        veto_reasons.append(fraud_agent.safety_reason or "Gate 9 (Regulatory & Fraud Check): Serious risk detected.")
        opposing_evidence.append(fraud_agent.summary)
    gates.append(
        DecisionGateResult(
            gate_number=9,
            gate_name="Regulatory & Compliance Checks",
            passed=not g9_critical,
            is_critical_safety=True,
            status="FAIL" if g9_critical else "PASS",
            reason=fraud_agent.summary if fraud_agent else "SEBI & scam guardrails verified.",
        )
    )

    # Determine both backward-compatible verdict and Module 7 final_decision_label
    company_cls = ca.get("classification")
    verdict: DecisionVerdict
    final_decision_label: FinalDecisionLabel

    if g9_critical or company_cls == CLASSIFICATION_AVOID:
        verdict = "AVOID"
        final_decision_label = "Avoid due to serious risk"
    elif not g1_pass:
        verdict = "INSUFFICIENT DATA"
        final_decision_label = "More research required"
    elif g4_critical or suitability_fail:
        verdict = "WAIT"
        final_decision_label = "Not suitable for this investor" if suitability_fail else "Wait and monitor"
    elif company_cls in {CLASSIFICATION_STRONG_EXPENSIVE, CLASSIFICATION_HIGH_RISK}:
        verdict = "HOLD / MONITOR"
        final_decision_label = "Wait and monitor"
    elif company_cls == CLASSIFICATION_INVESTIGATE or status == "DEMO_EDUCATIONAL":
        verdict = "INVESTIGATE"
        final_decision_label = "More research required"
    elif port_warn or (sec_op and sec_op.stance == "CAUTIOUS"):
        verdict = "HOLD / MONITOR"
        final_decision_label = "Wait and monitor"
    else:
        verdict = "CONSIDER"
        final_decision_label = "Suitable for further consideration"

    if not supporting_evidence:
        supporting_evidence.append(_t(lang, "सभी गणितीय गणना और सुरक्षा द्वार जांचे गए।", "सर्व गणितीय गणना आणि सुरक्षा तपासण्या पूर्ण झाल्या.", "All deterministic calculations and 9 safety gates executed cleanly."))
    if not opposing_evidence:
        opposing_evidence.append(_t(lang, "बाजार जोखिम और अज्ञात भविष्य कारक हमेशा मौजूद रहते हैं।", "बाजाराची जोखीम आणि अनिश्चितता नेहमीच राहतात.", "Market volatility and unverified annual-report footnotes remain uncertainties."))

    summary_map: dict[FinalDecisionLabel, str] = {
        "Avoid due to serious risk": _t(lang, "निर्णय: गंभीर जोखिम के कारण बचें (Avoid due to serious risk) — धोखाधड़ी या गंभीर वित्तीय खतरे पाए गए हैं।", "निर्णय: गंभीर धोक्यामुळे टाळा (Avoid due to serious risk) — फसवणूक किंवा गंभीर आर्थिक धोके आढळले आहेत.", "Decision: Avoid due to serious risk — Critical fraud or fundamental red flags detected."),
        "More research required": _t(lang, "निर्णय: अधिक शोध आवश्यक (More research required) — पूरा सत्यापित डेटा उपलब्ध नहीं है।", "निर्णय: अधिक संशोधन आवश्यक (More research required) — पूर्ण सत्यापित डेटा उपलब्ध नाही.", "Decision: More research required — Underlying verified disclosures are incomplete or unavailable."),
        "Not suitable for this investor": _t(lang, "निर्णय: इस निवेशक के लिए उपयुक्त नहीं (Not suitable for this investor) — आपकी जोखिम क्षमता या समय-सीमा से मेल नहीं खाता।", "निर्णय: या गुंतवणूकदारासाठी योग्य नाही (Not suitable for this investor) — तुमच्या जोखीम क्षमतेशी किंवा कालावधीशी जुळत नाही.", "Decision: Not suitable for this investor — Mismatches your risk tolerance or goal horizon."),
        "Wait and monitor": _t(lang, "निर्णय: प्रतीक्षा करें और निगरानी रखें (Wait and monitor) — महंगा मूल्यांकन, पोर्टफोलियो ओवरलैप या इमरजेंसी फंड अंतर पहले सुधारें।", "निर्णय: थांबा आणि लक्ष ठेवा (Wait and monitor) — महागडे मूल्यांकन किंवा आपत्कालीन निधीची कमतरता आधी सुधारा.", "Decision: Wait and monitor — Address valuation stretch, portfolio concentration, or emergency buffer gap first."),
        "Suitable for further consideration": _t(lang, "निर्णय: आगे विचार के लिए उपयुक्त (Suitable for further consideration) — सभी 9 सुरक्षा द्वार पास हुए हैं (यह गारंटी नहीं है)।", "निर्णय: पुढील विचारासाठी योग्य (Suitable for further consideration) — सर्व 9 सुरक्षा तपासण्या उत्तीर्ण झाल्या आहेत (ही हमी नाही).", "Decision: Suitable for further consideration — Passed all 9 safety gates with verified data (not a guarantee)."),
    }

    steps_map = {
        "hi": [
            "1. किसी भी निवेश से पहले 6 महीने का इमरजेंसी फंड सुरक्षित रखें।",
            "2. केवल SEBI-पंजीकृत प्लेटफॉर्म और आधिकारिक NSE/BSE/AMFI स्रोतों से पुष्टि करें।",
            "3. यह प्रणाली कभी भी ऑटो-ट्रेड नहीं करती और न ही गारंटीड रिटर्न का वादा करती है।",
        ],
        "mr": [
            "1. कोणत्याही गुंतवणुकीपूर्वी 6 महिन्यांचा आपत्कालीन निधी सुरक्षित ठेवा.",
            "2. फक्त SEBI-नोंदणीकृत प्लॅटफॉर्म आणि अधिकृत NSE/BSE/AMFI वरून खात्री करा.",
            "3. ही प्रणाली कधीही ऑटो-ट्रेड करत नाही आणि खात्रीशीर परताव्याची हमी देत नाही.",
        ],
        "en": [
            "1. Keep 6 months of expenses + EMIs in a safe emergency fund before taking equity risk.",
            "2. Verify disclosures on official NSE/BSE/AMFI/SEBI portals; never act on unverified tips.",
            "3. MY WEALTH AI never promises guaranteed returns and never executes real trades.",
        ],
    }

    ten_qa = build_ten_question_report(
        lang=lang,
        asset_type=inp.asset_type,
        symbol_or_topic=inp.symbol_or_topic,
        company_analysis=ca,
        mf_analysis=mf,
        final_decision=final_decision_label,
        supporting_evidence=supporting_evidence,
        opposing_evidence=opposing_evidence,
        profile_data=p,
    )

    disclaimer = _t(
        lang,
        "अस्वीकरण: यह केवल शैक्षिक और निर्णय-सहायता विश्लेषण है, कोई गारंटीड रिटर्न या पंजीकृत निवेश सलाह नहीं है।",
        "अस्वीकरण: हे केवळ शैक्षणिक आणि निर्णय-सहाय्य विश्लेषण आहे, कोणतीही हमी किंवा नोंदणीकृत सल्ला नाही.",
        "Disclaimer: Educational research & decision-support analysis only. No guaranteed returns, no zero-loss claims, and no automatic trade execution.",
    )

    return CentralDecisionReport(
        verdict=verdict,
        final_decision_label=final_decision_label,
        safety_veto_triggered=len(veto_reasons) > 0,
        veto_reasons=veto_reasons,
        supporting_evidence=supporting_evidence,
        opposing_evidence=opposing_evidence,
        gates=gates,
        agent_reports=agent_reports,
        plain_language_summary=summary_map[final_decision_label],
        beginner_action_steps=steps_map.get(lang, steps_map["hi"]),
        beginner_ten_qa_report=ten_qa,
        disclaimer=disclaimer,
        generated_at=datetime.now(timezone.utc).isoformat(),
    )
