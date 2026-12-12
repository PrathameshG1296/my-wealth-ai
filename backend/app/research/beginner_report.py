"""Module 8: Simple Beginner-Friendly 10-Question Research Reports in Hindi, Marathi, and English."""

from __future__ import annotations

from typing import Any

from app.agents.schemas import LanguageCode


def _t(lang: LanguageCode, hi: str, mr: str, en: str) -> str:
    return {"hi": hi, "mr": mr, "en": en}.get(lang, hi)


def glossary_for_beginners(lang: LanguageCode) -> list[dict[str, str]]:
    """Plain-language glossary explaining financial terms without jargon."""
    items = [
        (
            "P/E Ratio",
            "शेयर की कीमत कंपनी के 1 साल के मुनाफे से कितने गुना है (कम होने पर अक्सर सस्ता, बहुत ज़्यादा होने पर महंगा)।",
            "शेअरची किंमत कंपनीच्या वार्षिक नफ्याच्या किती पट आहे (खूप जास्त असल्यास शेअर महाग असू शकतो).",
            "How many times annual profit you pay for a share. Lower often means cheaper; very high means expensive.",
        ),
        (
            "ROE (Return on Equity)",
            "कंपनी अपने मालिकों/शेयरधारकों के ₹100 पर हर साल कितना मुनाफा कमाती है (15%+ अच्छा माना जाता है)।",
            "कंपनी भागधारकांच्या ₹100 वर दरवर्षी किती नफा कमावते (15%+ चांगले मानले जाते).",
            "How much profit the company earns per ₹100 of shareholders' money (15%+ is generally healthy).",
        ),
        (
            "Debt-to-Equity",
            "कंपनी पर अपनी पूंजी के मुकाबले कितना कर्ज है (0.5 से कम कर्ज सुरक्षित माना जाता है)।",
            "कंपनीच्या स्वतःच्या भांडवलाच्या तुलनेत कर्ज किती आहे (0.5 पेक्षा कमी सुरक्षित मानले जाते).",
            "Total loans compared to owner capital. Below 0.5 is conservative; above 1.5 carries debt risk.",
        ),
        (
            "NAV (Net Asset Value)",
            "म्यूचुअल फंड की 1 यूनिट की आज की कीमत। केवल कम NAV का मतलब सस्ता फंड नहीं होता!",
            "म्युच्युअल फंडाच्या 1 युनिटची आजची किंमत. कमी NAV म्हणजे स्वस्त फंड असे नसते!",
            "Price of 1 unit of a mutual fund. A lower NAV does NOT mean a fund is cheaper.",
        ),
        (
            "Sharpe Ratio",
            "जोखिम लेने के बदले फंड ने कितना अतिरिक्त मुनाफा दिया (0.7+ अच्छा, कम होना कमजोर प्रदर्शन)।",
            "घेतलेल्या जोखमीच्या बदल्यात फंडाने किती अतिरिक्त परतावा दिला (0.7+ चांगला मानला जातो).",
            "Extra return earned per unit of risk taken. Higher (0.7+) means smoother risk-adjusted performance.",
        ),
        (
            "Max Drawdown",
            "बुरे बाजार में फंड या शेयर अपने शिखर से सबसे ज़्यादा कितने % गिरा था।",
            "वाईट बाजारात फंड किंवा शेअर उच्चांकावरून जास्तीत जास्त किती % घसरला होता.",
            "The worst peak-to-bottom drop experienced during past market falls.",
        ),
    ]
    return [
        {"term": term, "simple_explanation": _t(lang, hi, mr, en)}
        for term, hi, mr, en in items
    ]


def build_ten_question_report(
    lang: LanguageCode,
    asset_type: str,
    symbol_or_topic: str,
    company_analysis: dict[str, Any],
    mf_analysis: dict[str, Any],
    final_decision: str,
    supporting_evidence: list[str],
    opposing_evidence: list[str],
    profile_data: dict[str, Any],
) -> dict[str, Any]:
    """Answer all 10 beginner questions clearly in Hindi, Marathi, or English."""
    if asset_type == "mutual_fund" and mf_analysis and mf_analysis.get("verification_status") != "DATA_UNAVAILABLE":
        name = mf_analysis.get("scheme_name", symbol_or_topic)
        amc = mf_analysis.get("amc", "DATA UNAVAILABLE")
        cat = mf_analysis.get("category", "DATA UNAVAILABLE")
        nav = mf_analysis.get("nav_inr")
        plan = mf_analysis.get("plan_type", "UNKNOWN")
        opt = mf_analysis.get("option_type", "UNKNOWN")
        ret = mf_analysis.get("returns") or {}
        risk = mf_analysis.get("risk_metrics") or {}
        q_list = [
            {
                "number": 1,
                "question": _t(lang, "1. यह क्या है?", "1. हे काय आहे?", "1. What is it?"),
                "answer": _t(
                    lang,
                    f"{name} एक भारतीय म्यूचुअल फंड योजना है जिसे {amc} चलाती है (श्रेणी: {cat}, प्लान: {plan} / {opt}, ताज़ा NAV: ₹{nav})।",
                    f"{name} ही {amc} ची भारतीय म्युच्युअल फंड योजना आहे (श्रेणी: {cat}, प्लॅन: {plan} / {opt}, ताजा NAV: ₹{nav}).",
                    f"{name} is an Indian mutual fund managed by {amc} (Category: {cat}, Plan: {plan} / {opt}, Latest NAV: ₹{nav}).",
                ),
            },
            {
                "number": 2,
                "question": _t(lang, "2. यह पैसा कैसे बनाता है?", "2. हे पैसे कसे कमावते?", "2. How does it make money?"),
                "answer": _t(
                    lang,
                    "यह कई निवेशकों का पैसा मिलाकर कई कंपनियों या बॉन्ड्स में लगाता है। जब उन कंपनियों का मूल्य बढ़ता है या ब्याज/डिविडेंड आता है, तो आपकी यूनिट (NAV) बढ़ती है।",
                    "हे अनेक गुंतवणूकदारांचे पैसे एकत्र करून विविध कंपन्या किंवा बाँड्समध्ये गुंतवते. कंपन्यांचे मूल्य वाढल्यास किंवा व्याज/लाभांश मिळाल्यास तुमची NAV वाढते.",
                    "It pools money from investors into diversified stocks or bonds. As underlying holdings grow or earn interest/dividends, the fund NAV changes.",
                ),
            },
            {
                "number": 3,
                "question": _t(lang, "3. क्या इसकी स्थिति स्वस्थ है?", "3. याची स्थिती मजबूत आहे का?", "3. Is its financial position healthy?"),
                "answer": _t(
                    lang,
                    f"3-साल CAGR: {ret.get('cagr_3y_pct') or 'DATA UNAVAILABLE'}%, 5-साल CAGR: {ret.get('cagr_5y_pct') or 'DATA UNAVAILABLE'}%, Sharpe अनुपात: {risk.get('sharpe_ratio') or 'DATA UNAVAILABLE'}।",
                    f"3-वर्ष CAGR: {ret.get('cagr_3y_pct') or 'DATA UNAVAILABLE'}%, 5-वर्ष CAGR: {ret.get('cagr_5y_pct') or 'DATA UNAVAILABLE'}%, Sharpe गुणोत्तर: {risk.get('sharpe_ratio') or 'DATA UNAVAILABLE'}.",
                    f"3Y CAGR: {ret.get('cagr_3y_pct') or 'DATA UNAVAILABLE'}%, 5Y CAGR: {ret.get('cagr_5y_pct') or 'DATA UNAVAILABLE'}%, Sharpe Ratio: {risk.get('sharpe_ratio') or 'DATA UNAVAILABLE'}.",
                ),
            },
            {
                "number": 4,
                "question": _t(lang, "4. इसकी कमजोरियाँ क्या हैं?", "4. याचे कमकुवत मुद्दे काय आहेत?", "4. What are its weaknesses?"),
                "answer": "; ".join(opposing_evidence[:3]) or _t(lang, "खर्च अनुपात (Expense Ratio) और ताज़ा पोर्टफोलियो होल्डिंग्स AMC फैक्टशीट से जांचनी होंगी (DATA UNAVAILABLE)।", "खर्च प्रमाण (Expense Ratio) आणि पोर्टफोलिओ होल्डिंग्स AMC फॅक्टशीटमधून तपासावे लागतील (DATA UNAVAILABLE).", "Expense ratio, exit load, and monthly stock holdings must be checked on the AMC factsheet (DATA UNAVAILABLE)."),
            },
            {
                "number": 5,
                "question": _t(lang, "5. भविष्य की संभावना क्या है?", "5. भविष्यातील अंदाज काय आहे?", "5. What is its future outlook?"),
                "answer": _t(
                    lang,
                    "रिटर्न बाजार के चक्र पर निर्भर करते हैं—गारंटी नहीं होती। 5+ साल की लंबी अवधि और Direct-Growth प्लान से बेहतर परिणाम की संभावना बढ़ती है।",
                    "परतावा बाजाराच्या चक्रावर अवलंबून असतो—हमी नसते. 5+ वर्षांची दीर्घ मुदत आणि Direct-Growth प्लॅन फायदेशीर ठरतात.",
                    "Future returns depend on market cycles with no guarantees. Staying invested 5+ years in a Direct-Growth plan improves compounding odds.",
                ),
            },
            {
                "number": 6,
                "question": _t(lang, "6. क्या वर्तमान कीमत/प्लान आकर्षक है?", "6. सध्याची किंमत/प्लॅन योग्य आहे का?", "6. Is its current valuation/plan attractive?"),
                "answer": _t(
                    lang,
                    f"प्लान प्रकार: {plan}। यदि यह Regular है तो Direct चुनना बेहतर होगा ताकि कमीशन बचे। कम NAV को सस्ता न समझें।",
                    f"प्लॅन प्रकार: {plan}. हा Regular असल्यास कमिशन वाचवण्यासाठी Direct निवडा. कमी NAV म्हणजे स्वस्त समजू नका.",
                    f"Plan type is {plan}. Prefer Direct over Regular to save annual commission; never judge a fund by low NAV.",
                ),
            },
            {
                "number": 7,
                "question": _t(lang, "7. क्या गलत हो सकता है?", "7. काय चूक होऊ शकते?", "7. What can go wrong?"),
                "answer": _t(
                    lang,
                    f"बाजार में मंदी आने पर फंड गिर सकता है (ऐतिहासिक अधिकतम गिरावट: {risk.get('max_drawdown_pct') or 'DATA UNAVAILABLE'}%)। घबराकर बीच में बेचने पर स्थायी नुकसान हो सकता है।",
                    f"बाजारात मंदी आल्यास फंड घसरू शकतो (ऐतिहासिक कमाल घसरण: {risk.get('max_drawdown_pct') or 'DATA UNAVAILABLE'}%). घाबरून विकल्यास कायमचा तोटा होऊ शकतो.",
                    f"Market downturns can drop fund value (historical Max Drawdown: {risk.get('max_drawdown_pct') or 'DATA UNAVAILABLE'}%). Panic-selling during drops locks in losses.",
                ),
            },
            {
                "number": 8,
                "question": _t(lang, "8. क्या यह मेरी आर्थिक स्थिति के लिए उपयुक्त है?", "8. हे माझ्या आर्थिक परिस्थितीसाठी योग्य आहे का?", "8. Is it suitable for my financial situation?"),
                "answer": _t(
                    lang,
                    f"निर्णय: {final_decision}। सुनिश्चित करें कि आपके पास 6 महीने का इमरजेंसी फंड पहले से अलग है।",
                    f"निर्णय: {final_decision}. तुमच्याकडे आधी 6 महिन्यांचा आपत्कालीन निधी वेगळा आहे याची खात्री करा.",
                    f"Assessment: {final_decision}. Ensure a 6-month emergency fund is separately protected first.",
                ),
            },
            {
                "number": 9,
                "question": _t(lang, "9. मुझे आगे क्या निगरानी करनी चाहिए?", "9. पुढे काय निरीक्षण करावे?", "9. What should I monitor?"),
                "answer": _t(
                    lang,
                    "हर 6 महीने में खर्च अनुपात (Expense Ratio), अपने लक्ष्य की अवधि, और पोर्टफोलियो ओवरलैप की जांच करें।",
                    "दर 6 महिन्यांनी Expense Ratio, ध्येयाचा कालावधी आणि पोर्टफोलिओ ओव्हरलॅप तपासा.",
                    "Monitor expense ratio, goal horizon alignment, and portfolio overlap every 6 months.",
                ),
            },
            {
                "number": 10,
                "question": _t(lang, "10. इस निष्कर्ष के पक्ष और विपक्ष में क्या सबूत हैं?", "10. या निष्कर्षाचे समर्थन आणि विरोधात कोणते पुरावे आहेत?", "10. What evidence supports and opposes the conclusion?"),
                "answer": _t(
                    lang,
                    f"पक्ष: {'; '.join(supporting_evidence[:3]) or 'AMFI सत्यापित NAV'} | विपक्ष/सावधानी: {'; '.join(opposing_evidence[:3]) or 'कोई प्रमुख चेतावनी नहीं'}",
                    f"समर्थन: {'; '.join(supporting_evidence[:3]) or 'AMFI सत्यापित NAV'} | विरोध/सावधानता: {'; '.join(opposing_evidence[:3]) or 'कोणताही मोठा धोका नाही'}",
                    f"Supporting: {'; '.join(supporting_evidence[:3]) or 'AMFI verified NAV'} | Opposing: {'; '.join(opposing_evidence[:3]) or 'No major flags'}",
                ),
            },
        ]
        return {
            "subject": name,
            "questions": q_list,
            "glossary": glossary_for_beginners(lang),
        }

    # Stock / Company 10-question report
    c = company_analysis or {}
    if not c or c.get("verification_status") == "DATA_UNAVAILABLE":
        return {
            "subject": symbol_or_topic,
            "questions": [
                {
                    "number": i,
                    "question": q_txt,
                    "answer": _t(
                        lang,
                        "DATA UNAVAILABLE — इस कंपनी का सत्यापित वित्तीय डेटा अभी उपलब्ध नहीं है। बिना सत्यापन के निवेश न करें।",
                        "DATA UNAVAILABLE — या कंपनीचा सत्यापित आर्थिक डेटा सध्या उपलब्ध नाही. पडताळणीशिवाय गुंतवणूक करू नका.",
                        "DATA UNAVAILABLE — Verified financial data for this company could not be retrieved. Do not invest without verified filings.",
                    ),
                }
                for i, q_txt in enumerate(
                    [
                        _t(lang, "1. यह क्या है?", "1. हे काय आहे?", "1. What is it?"),
                        _t(lang, "2. यह पैसा कैसे कमाती है?", "2. ही कंपनी पैसे कसे कमावते?", "2. How does it make money?"),
                        _t(lang, "3. क्या इसकी आर्थिक स्थिति स्वस्थ है?", "3. याची आर्थिक स्थिती मजबूत आहे का?", "3. Is its financial position healthy?"),
                        _t(lang, "4. इसकी कमजोरियाँ क्या हैं?", "4. याचे कमकुवत मुद्दे काय आहेत?", "4. What are its weaknesses?"),
                        _t(lang, "5. भविष्य की संभावना क्या है?", "5. भविष्यातील अंदाज काय आहे?", "5. What is its future outlook?"),
                        _t(lang, "6. क्या वर्तमान कीमत आकर्षक है?", "6. सध्याची किंमत आकर्षक आहे का?", "6. Is its current valuation attractive?"),
                        _t(lang, "7. क्या गलत हो सकता है?", "7. काय चूक होऊ शकते?", "7. What can go wrong?"),
                        _t(lang, "8. क्या यह मेरी आर्थिक स्थिति के लिए उपयुक्त है?", "8. हे माझ्या आर्थिक परिस्थितीसाठी योग्य आहे का?", "8. Is it suitable for my financial situation?"),
                        _t(lang, "9. मुझे आगे क्या निगरानी करनी चाहिए?", "9. पुढे काय निरीक्षण करावे?", "9. What should I monitor?"),
                        _t(lang, "10. निष्कर्ष के सबूत क्या हैं?", "10. निष्कर्षाचे पुरावे काय आहेत?", "10. What evidence supports the conclusion?"),
                    ],
                    start=1,
                )
            ],
            "glossary": glossary_for_beginners(lang),
        }

    f = c.get("fundamentals") or {}
    val = c.get("valuation_analysis") or {}
    gov = c.get("governance_and_shareholding") or {}
    cname = c.get("company_name", symbol_or_topic)
    price = c.get("current_price_inr")

    q_list = [
        {
            "number": 1,
            "question": _t(lang, "1. यह कंपनी क्या है?", "1. ही कंपनी काय आहे?", "1. What is it?"),
            "answer": _t(
                lang,
                f"{cname} ({c.get('symbol')}) {c.get('sector')} क्षेत्र की सूचीबद्ध कंपनी है। वर्तमान सत्यापित कीमत: ₹{price if price is not None else 'DATA UNAVAILABLE'}।",
                f"{cname} ({c.get('symbol')}) ही {c.get('sector')} क्षेत्रातील सूचीबद्ध कंपनी आहे. सध्याची सत्यापित किंमत: ₹{price if price is not None else 'DATA UNAVAILABLE'}.",
                f"{cname} ({c.get('symbol')}) is a listed company in {c.get('sector')} ({c.get('industry')}). Current verified price: ₹{price if price is not None else 'DATA UNAVAILABLE'}.",
            ),
        },
        {
            "number": 2,
            "question": _t(lang, "2. यह पैसा कैसे कमाती है?", "2. ही कंपनी पैसे कसे कमावते?", "2. How does it make money?"),
            "answer": str(c.get("business_model_summary", "DATA UNAVAILABLE"))[:450],
        },
        {
            "number": 3,
            "question": _t(lang, "3. क्या इसकी आर्थिक स्थिति स्वस्थ है?", "3. याची आर्थिक स्थिती मजबूत आहे का?", "3. Is its financial position healthy?"),
            "answer": _t(
                lang,
                f"ROE: {f.get('roe_pct') or 'DATA UNAVAILABLE'}%, कर्ज/पूंजी (D/E): {f.get('debt_to_equity') if f.get('debt_to_equity') is not None else 'DATA UNAVAILABLE'}, ऑपरेटिंग मार्जिन: {f.get('operating_margin_pct') or 'DATA UNAVAILABLE'}%, नकद प्रवाह (OCF): {f.get('operating_cashflow_inr') or 'DATA UNAVAILABLE'}।",
                f"ROE: {f.get('roe_pct') or 'DATA UNAVAILABLE'}%, कर्ज/भांडवल (D/E): {f.get('debt_to_equity') if f.get('debt_to_equity') is not None else 'DATA UNAVAILABLE'}, ऑपरेटिंग मार्जिन: {f.get('operating_margin_pct') or 'DATA UNAVAILABLE'}%, रोख प्रवाह (OCF): {f.get('operating_cashflow_inr') or 'DATA UNAVAILABLE'}.",
                f"ROE: {f.get('roe_pct') or 'DATA UNAVAILABLE'}%, Debt/Equity: {f.get('debt_to_equity') if f.get('debt_to_equity') is not None else 'DATA UNAVAILABLE'}, Operating Margin: {f.get('operating_margin_pct') or 'DATA UNAVAILABLE'}%, Operating Cash Flow: {f.get('operating_cashflow_inr') or 'DATA UNAVAILABLE'}.",
            ),
        },
        {
            "number": 4,
            "question": _t(lang, "4. इसकी कमजोरियाँ और अनसत्यापित हिस्से क्या हैं?", "4. याचे कमकुवत मुद्दे आणि अपूर्ण माहिती कोणती?", "4. What are its weaknesses?"),
            "answer": (
                ("; ".join(opposing_evidence[:3]) + " | ") if opposing_evidence else ""
            ) + _t(
                lang,
                f"प्रमोटर गिरवी (Pledging), ऑडिटर टिप्पणी और कानूनी मामले: {gov.get('promoter_pledging_pct')}",
                f"प्रमोटर गहाण शेअर्स, ऑडिटर शेरे आणि कायदेशीर जोखीम: {gov.get('promoter_pledging_pct')}",
                f"Promoter pledging, auditor remarks & legal filings: {gov.get('promoter_pledging_pct')}",
            ),
        },
        {
            "number": 5,
            "question": _t(lang, "5. भविष्य की संभावना क्या है?", "5. भविष्यातील अंदाज काय आहे?", "5. What is its future outlook?"),
            "answer": _t(
                lang,
                f"बिक्री वृद्धि: {f.get('revenue_growth_pct') or 'DATA UNAVAILABLE'}%, मुनाफा वृद्धि: {f.get('net_profit_growth_pct') or 'DATA UNAVAILABLE'}%। वर्गीकरण: {c.get('classification')}।",
                f"विक्री वाढ: {f.get('revenue_growth_pct') or 'DATA UNAVAILABLE'}%, नफा वाढ: {f.get('net_profit_growth_pct') or 'DATA UNAVAILABLE'}%. वर्गीकरण: {c.get('classification')}.",
                f"Revenue growth: {f.get('revenue_growth_pct') or 'DATA UNAVAILABLE'}%, Profit growth: {f.get('net_profit_growth_pct') or 'DATA UNAVAILABLE'}%. Research classification: {c.get('classification')}.",
            ),
        },
        {
            "number": 6,
            "question": _t(lang, "6. क्या वर्तमान कीमत आकर्षक है?", "6. सध्याची किंमत आकर्षक आहे का?", "6. Is its current valuation attractive?"),
            "answer": _t(
                lang,
                f"P/E: {f.get('pe_ratio') or 'DATA UNAVAILABLE'}x, P/B: {f.get('pb_ratio') or 'DATA UNAVAILABLE'}x, रूढ़िवादी आंतरिक मूल्य अनुमान: ₹{val.get('intrinsic_value_estimate_inr') or 'DATA UNAVAILABLE'} (अनुमानित सुरक्षा मार्जिन: {val.get('margin_of_safety_pct') or 'DATA UNAVAILABLE'}%)।",
                f"P/E: {f.get('pe_ratio') or 'DATA UNAVAILABLE'}x, P/B: {f.get('pb_ratio') or 'DATA UNAVAILABLE'}x, रूढीवादी अंतर्गत मूल्य अंदाज: ₹{val.get('intrinsic_value_estimate_inr') or 'DATA UNAVAILABLE'} (सुरक्षा मार्जिन: {val.get('margin_of_safety_pct') or 'DATA UNAVAILABLE'}%).",
                f"P/E: {f.get('pe_ratio') or 'DATA UNAVAILABLE'}x, P/B: {f.get('pb_ratio') or 'DATA UNAVAILABLE'}x, Conservative intrinsic value estimate: ₹{val.get('intrinsic_value_estimate_inr') or 'DATA UNAVAILABLE'} (Margin of safety: {val.get('margin_of_safety_pct') or 'DATA UNAVAILABLE'}%).",
            ),
        },
        {
            "number": 7,
            "question": _t(lang, "7. क्या गलत हो सकता है?", "7. काय चूक होऊ शकते?", "7. What can go wrong?"),
            "answer": _t(
                lang,
                "कंपनी का मुनाफा घटने, उद्योग मंदी या अधिक मूल्यांकन (P/E) कम होने पर शेयर की कीमत 20%–40% तक गिर सकती है।",
                "कंपनीचा नफा घटल्यास, उद्योगात मंदी आल्यास किंवा P/E कमी झाल्यास शेअरची किंमत 20%–40% घसरू शकते.",
                "Earnings slowdowns, industry competition, or P/E multiple compression can cause 20%–40% downside in bear phases.",
            ),
        },
        {
            "number": 8,
            "question": _t(lang, "8. क्या यह मेरी आर्थिक स्थिति के लिए उपयुक्त है?", "8. हे माझ्या आर्थिक परिस्थितीसाठी योग्य आहे का?", "8. Is it suitable for my financial situation?"),
            "answer": _t(
                lang,
                f"व्यक्तिगत निर्णय: {final_decision}। नए निवेशकों के लिए सीधे शेयर के बजाय डायवर्सिफाइड इंडेक्स/फ्लेक्सी-कैप फंड अक्सर कम जोखिम भरे होते हैं।",
                f"वैयक्तिक निर्णय: {final_decision}. नवीन गुंतवणूकदारांसाठी थेट शेअरऐवजी इंडेक्स/फ्लेक्सी-कॅप फंड कमी जोखमीचे असतात.",
                f"Personalized decision: {final_decision}. For beginners, diversified index/flexi-cap mutual funds carry lower single-company risk than direct stocks.",
            ),
        },
        {
            "number": 9,
            "question": _t(lang, "9. मुझे आगे क्या निगरानी करनी चाहिए?", "9. पुढे काय निरीक्षण करावे?", "9. What should I monitor?"),
            "answer": _t(
                lang,
                "तिमाही बिक्री और मुनाफा, कर्ज का स्तर, ऑपरेटिंग नकद प्रवाह और प्रमोटर शेयरधारिता (NSE/BSE फाइलिंग पर) देखें।",
                "तिमाही विक्री आणि नफा, कर्जाची पातळी, ऑपरेटिंग रोख प्रवाह आणि प्रमोटर हिस्सेदारी (NSE/BSE वर) तपासा.",
                "Monitor quarterly revenue & profit margins, debt levels, operating cash flow, and NSE/BSE shareholding/pledging filings.",
            ),
        },
        {
            "number": 10,
            "question": _t(lang, "10. निष्कर्ष के पक्ष और विपक्ष में क्या सबूत हैं?", "10. या निष्कर्षाचे समर्थन आणि विरोधात कोणते पुरावे आहेत?", "10. What evidence supports and opposes the conclusion?"),
            "answer": _t(
                lang,
                f"पक्ष: {'; '.join(supporting_evidence[:3]) or 'सीमित डेटा'} | विपक्ष: {'; '.join(opposing_evidence[:3]) or 'कोई गंभीर लाल झंडा नहीं'}",
                f"समर्थन: {'; '.join(supporting_evidence[:3]) or 'मर्यादित डेटा'} | विरोध: {'; '.join(opposing_evidence[:3]) or 'गंभीर धोका नाही'}",
                f"Supporting: {'; '.join(supporting_evidence[:3]) or 'Limited data'} | Opposing: {'; '.join(opposing_evidence[:3]) or 'No critical red flags'}",
            ),
        },
    ]

    return {
        "subject": cname,
        "questions": q_list,
        "glossary": glossary_for_beginners(lang),
    }
