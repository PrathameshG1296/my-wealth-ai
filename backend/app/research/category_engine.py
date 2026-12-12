"""Category-First Investment Research Engine across 22 Indian Investment Categories.

Strict Rules:
- Never fabricate fund names, company holdings, NAVs, prices, or returns.
- Every item shows its source_url, data_date, and retrieval_timestamp.
- If underlying AMC portfolio disclosures are not imported/available, report DATA UNAVAILABLE.
- Never execute actual trades. Always check personal suitability and risk.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.agents.schemas import LanguageCode
from app.calculations.engine import (
    calculate_compound_interest,
    calculate_sip_scenarios,
    check_emergency_fund,
    estimate_indian_tax,
)
from app.data.sources import (
    AMFI_NAV_URL,
    fetch_mfapi_scheme_history,
    fetch_stock_quote,
    search_amfi_mutual_funds,
)
from app.models import FinancialProfile, MutualFundPortfolioHolding, PortfolioHolding
from app.research.mf_engine import analyze_mf_scheme_payload, compare_mutual_funds
from app.research.stock_engine import research_and_persist_company


def _t(lang: LanguageCode, hi: str, mr: str, en: str) -> str:
    return {"hi": hi, "mr": mr, "en": en}.get(lang, hi)


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


# All 22 Category Definitions
CATEGORIES: list[dict[str, Any]] = [
    # ---- MUTUAL FUNDS (12) ----
    {
        "id": "large_cap",
        "group": "mutual_funds",
        "kind": "amfi_mf",
        "amfi_matchers": ["large cap fund"],
        "risk_level": "High",
        "min_horizon_years": 5,
        "base_return_pct": 11.5,
        "names": {"en": "Large Cap", "hi": "लार्ज कैप फंड", "mr": "लार्ज कॅप फंड"},
        "sebi_rule": {
            "en": "SEBI Mandate: Minimum 80% in top 100 Indian companies by market capitalization.",
            "hi": "SEBI नियम: कम से कम 80% पैसा भारत की शीर्ष 100 बड़ी कंपनियों में लगना अनिवार्य है।",
            "mr": "SEBI नियम: किमान 80% गुंतवणूक भारतातील आघाडीच्या 100 मोठ्या कंपन्यांमध्ये असणे बंधनकारक आहे.",
        },
        "tax_rule": "Equity Taxation: LTCG 12.5% above ₹1.25L/yr (>12M); STCG 20% (<12M).",
    },
    {
        "id": "mid_cap",
        "group": "mutual_funds",
        "kind": "amfi_mf",
        "amfi_matchers": ["mid cap fund"],
        "risk_level": "Very High",
        "min_horizon_years": 7,
        "base_return_pct": 13.0,
        "names": {"en": "Mid Cap", "hi": "मिड कैप फंड", "mr": "मिड कॅप फंड"},
        "sebi_rule": {
            "en": "SEBI Mandate: Minimum 65% in 101st–250th ranked mid-sized companies.",
            "hi": "SEBI नियम: कम से कम 65% पैसा रैंक 101–250 वाली मध्यम कंपनियों में लगता है।",
            "mr": "SEBI नियम: किमान 65% गुंतवणूक 101–250 क्रमांकाच्या मध्यम कंपन्यांमध्ये असते.",
        },
        "tax_rule": "Equity Taxation: LTCG 12.5% above ₹1.25L/yr (>12M); STCG 20% (<12M).",
    },
    {
        "id": "small_cap",
        "group": "mutual_funds",
        "kind": "amfi_mf",
        "amfi_matchers": ["small cap fund"],
        "risk_level": "Very High (Sharp Drawdowns)",
        "min_horizon_years": 7,
        "base_return_pct": 13.5,
        "names": {"en": "Small Cap", "hi": "स्मॉल कैप फंड", "mr": "स्मॉल कॅप फंड"},
        "sebi_rule": {
            "en": "SEBI Mandate: Minimum 65% in companies ranked 251st and below. High volatility & liquidity risk.",
            "hi": "SEBI नियम: कम से कम 65% पैसा 251 से नीचे की छोटी कंपनियों में। बहुत अधिक उतार-चढ़ाव।",
            "mr": "SEBI नियम: किमान 65% गुंतवणूक 251 च्या पुढील लहान कंपन्यांमध्ये. जास्त चढ-उतार असतात.",
        },
        "tax_rule": "Equity Taxation: LTCG 12.5% above ₹1.25L/yr (>12M); STCG 20% (<12M).",
    },
    {
        "id": "flexi_cap",
        "group": "mutual_funds",
        "kind": "amfi_mf",
        "amfi_matchers": ["flexi cap fund"],
        "risk_level": "Very High",
        "min_horizon_years": 5,
        "base_return_pct": 12.0,
        "names": {"en": "Flexi Cap", "hi": "फ्लेक्सी कैप फंड", "mr": "फ्लेक्सी कॅप फंड"},
        "sebi_rule": {
            "en": "SEBI Mandate: Minimum 65% equity with total flexibility across Large, Mid, and Small Cap.",
            "hi": "SEBI नियम: कम से कम 65% इक्विटी, फंड मैनेजर लार्ज/मिड/स्मॉल में कहीं भी बदल सकता है।",
            "mr": "SEBI नियम: किमान 65% इक्विटी, लार्ज/मिड/स्मॉल मध्ये गुंतवणुकीचे पूर्ण स्वातंत्र्य.",
        },
        "tax_rule": "Equity Taxation: LTCG 12.5% above ₹1.25L/yr (>12M); STCG 20% (<12M).",
    },
    {
        "id": "multi_cap",
        "group": "mutual_funds",
        "kind": "amfi_mf",
        "amfi_matchers": ["multi cap fund"],
        "risk_level": "Very High",
        "min_horizon_years": 6,
        "base_return_pct": 12.5,
        "names": {"en": "Multi Cap", "hi": "मल्टी कैप फंड", "mr": "मल्टी कॅप फंड"},
        "sebi_rule": {
            "en": "SEBI Mandate: Minimum 75% equity with compulsory 25%+ Large Cap, 25%+ Mid Cap, and 25%+ Small Cap allocation at all times.",
            "hi": "SEBI नियम: कम से कम 75% इक्विटी जिसमें हर समय न्यूनतम 25% लार्ज कैप, 25% मिड कैप और 25% स्मॉल कैप अनिवार्य है।",
            "mr": "SEBI नियम: किमान 75% इक्विटी ज्यात नेहमी किमान 25% लार्ज कॅप, 25% मिड कॅप आणि 25% स्मॉल कॅप असणे बंधनकारक आहे.",
        },
        "tax_rule": "Equity Taxation: LTCG 12.5% above ₹1.25L/yr (>12M); STCG 20% (<12M).",
    },
    {
        "id": "focused",
        "group": "mutual_funds",
        "kind": "amfi_mf",
        "amfi_matchers": ["focused fund"],
        "risk_level": "Very High (Concentrated)",
        "min_horizon_years": 5,
        "base_return_pct": 12.0,
        "names": {"en": "Focused Fund", "hi": "फोकस्ड फंड", "mr": "फोकस्ड फंड"},
        "sebi_rule": {
            "en": "SEBI Mandate: Maximum 30 stocks allowed; minimum 65% in equity. Higher single-stock risk.",
            "hi": "SEBI नियम: अधिकतम 30 कंपनियों में ही निवेश; कम से कम 65% इक्विटी। केंद्रित जोखिम अधिक।",
            "mr": "SEBI नियम: कमाल 30 कंपन्यांमध्येच गुंतवणूक; किमान 65% इक्विटी.",
        },
        "tax_rule": "Equity Taxation: LTCG 12.5% above ₹1.25L/yr (>12M); STCG 20% (<12M).",
    },
    {
        "id": "elss",
        "group": "mutual_funds",
        "kind": "amfi_mf",
        "amfi_matchers": ["elss"],
        "risk_level": "Very High (3Y Lock-in)",
        "min_horizon_years": 5,
        "base_return_pct": 12.0,
        "names": {"en": "ELSS", "hi": "ELSS (टैक्स सेवर)", "mr": "ELSS (कर बचत)"},
        "sebi_rule": {
            "en": "SEBI Mandate: Minimum 80% equity with mandatory 3-year lock-in per installment; Section 80C eligible (Old Tax Regime).",
            "hi": "SEBI नियम: कम से कम 80% इक्विटी और प्रत्येक किस्त पर 3 साल का लॉक-इन। पुरानी कर व्यवस्था में 80C लाभ।",
            "mr": "SEBI नियम: किमान 80% इक्विटी आणि 3 वर्षांचा लॉक-इन कालावधी. जुन्या कर प्रणालीत 80C सवलत.",
        },
        "tax_rule": "3Y lock-in; LTCG 12.5% above ₹1.25L/yr; Section 80C up to ₹1.5L (Old Regime).",
    },
    {
        "id": "sectoral",
        "group": "mutual_funds",
        "kind": "amfi_mf",
        "amfi_matchers": ["sectoral fund", "sectoral/ thematic"],
        "risk_level": "Extremely High (Cyclical)",
        "min_horizon_years": 7,
        "base_return_pct": 12.0,
        "names": {"en": "Sectoral Funds", "hi": "सेक्टोरल फंड", "mr": "सेक्टोरल फंड"},
        "sebi_rule": {
            "en": "SEBI Mandate: Minimum 80% in a single sector (e.g., Banking, IT, Pharma). Very high cycle timing risk for beginners.",
            "hi": "SEBI नियम: कम से कम 80% एक ही सेक्टर (जैसे बैंकिंग/आईटी/फार्मा) में। नए निवेशकों के लिए ऊंचा जोखिम।",
            "mr": "SEBI नियम: किमान 80% एकाच क्षेत्रात गुंतवणूक. नवशिक्यांसाठी खूप जास्त जोखीम.",
        },
        "tax_rule": "Equity Taxation: LTCG 12.5% above ₹1.25L/yr (>12M); STCG 20% (<12M).",
    },
    {
        "id": "thematic",
        "group": "mutual_funds",
        "kind": "amfi_mf",
        "amfi_matchers": ["thematic fund", "sectoral/ thematic"],
        "risk_level": "Extremely High (Thematic)",
        "min_horizon_years": 7,
        "base_return_pct": 12.0,
        "names": {"en": "Thematic Funds", "hi": "थीमैटिक फंड", "mr": "थीमॅटिक फंड"},
        "sebi_rule": {
            "en": "SEBI Mandate: Minimum 80% in one theme (PSU, Manufacturing, Consumption). Not diversified core holdings.",
            "hi": "SEBI नियम: कम से कम 80% किसी एक थीम में। मुख्य पोर्टफोलियो की नींव के लिए उपयुक्त नहीं।",
            "mr": "SEBI नियम: किमान 80% एकाच थीममध्ये गुंतवणूक. मुख्य पोर्टफोलिओसाठी जोखमीचे.",
        },
        "tax_rule": "Equity Taxation: LTCG 12.5% above ₹1.25L/yr (>12M); STCG 20% (<12M).",
    },
    {
        "id": "index",
        "group": "mutual_funds",
        "kind": "amfi_mf",
        "amfi_matchers": ["index funds"],
        "risk_level": "High (Market Benchmark)",
        "min_horizon_years": 5,
        "base_return_pct": 11.5,
        "names": {"en": "Index Funds", "hi": "इंडेक्स फंड", "mr": "इंडेक्स फंड"},
        "sebi_rule": {
            "en": "SEBI Mandate: Minimum 95% replicating a market index (like Nifty 50 / Sensex). Low cost, transparent, zero manager bias.",
            "hi": "SEBI नियम: कम से कम 95% पैसा सीधे सूचकांक (जैसे Nifty 50) में लगता है। कम खर्च और पारदर्शी।",
            "mr": "SEBI नियम: किमान 95% गुंतवणूक थेट निर्देशांकाची (उदा. Nifty 50) नक्कल करते. कमी खर्च.",
        },
        "tax_rule": "Equity Index: LTCG 12.5% (>12M) above ₹1.25L/yr; Debt Index: Slab rate.",
    },
    {
        "id": "hybrid",
        "group": "mutual_funds",
        "kind": "amfi_mf",
        "amfi_matchers": ["hybrid scheme", "hybrid schemes"],
        "risk_level": "Moderate to High",
        "min_horizon_years": 3,
        "base_return_pct": 9.5,
        "names": {"en": "Hybrid Funds", "hi": "हाइब्रिड फंड", "mr": "हायब्रिड फंड"},
        "sebi_rule": {
            "en": "Mix of Equity + Debt/Arbitrage (e.g., Aggressive Hybrid 65-80% equity, Conservative Hybrid 10-25% equity).",
            "hi": "इक्विटी और डेट का मिश्रण, जिससे बाजार गिरने पर झटका कुछ कम लगता है।",
            "mr": "इक्विटी आणि डेटचे मिश्रण, ज्यामुळे बाजारातील घसरणीचा धक्का थोडा कमी बसतो.",
        },
        "tax_rule": "Equity-oriented (>=65% equity): Equity tax; Debt-oriented: Income slab rate.",
    },
    {
        "id": "debt",
        "group": "mutual_funds",
        "kind": "amfi_mf",
        "amfi_matchers": ["debt scheme", "income/debt oriented"],
        "risk_level": "Low to Moderate",
        "min_horizon_years": 1,
        "base_return_pct": 6.8,
        "names": {"en": "Debt Funds", "hi": "डेट फंड", "mr": "डेट फंड"},
        "sebi_rule": {
            "en": "Invests in government bonds, treasury bills, and corporate bonds (Liquid, Overnight, Short Duration, Gilt).",
            "hi": "सरकारी बॉन्ड और सुरक्षित कर्ज पत्रों में निवेश। कम समय के लक्ष्य व इमरजेंसी बफर के लिए उपयोगी।",
            "mr": "सरकारी बाँड्स आणि सुरक्षित कर्जरोख्यांमध्ये गुंतवणूक. अल्प मुदतीसाठी उपयुक्त.",
        },
        "tax_rule": "Gains taxed at investor's Income Tax Slab Rate (post April 2023 rules).",
    },
    # ---- OTHER INVESTMENTS (10) ----
    {
        "id": "direct_stocks",
        "group": "other",
        "kind": "nse_stocks",
        "symbols": ["TCS.NS", "HDFCBANK.NS", "INFY.NS", "ITC.NS", "RELIANCE.NS", "ICICIBANK.NS"],
        "risk_level": "Very High (Single-Company Risk)",
        "min_horizon_years": 5,
        "base_return_pct": 12.0,
        "names": {"en": "Direct Stocks", "hi": "सीधे शेयर (Stocks)", "mr": "थेट शेअर्स (Stocks)"},
        "sebi_rule": {
            "en": "Direct ownership of NSE/BSE listed companies. Requires tracking quarterly earnings, debt, cash flows, and governance.",
            "hi": "NSE/BSE कंपनियों में सीधी हिस्सेदारी। तिमाही नतीजे, कर्ज और नकद प्रवाह की निगरानी जरूरी है।",
            "mr": "NSE/BSE कंपन्यांमधील थेट मालकी. तिमाही निकाल, कर्ज आणि रोख प्रवाह तपासणे आवश्यक असते.",
        },
        "tax_rule": "LTCG 12.5% above ₹1.25L/yr (>12M); STCG 20% (<12M).",
    },
    {
        "id": "etfs",
        "group": "other",
        "kind": "etf_combo",
        "amfi_matchers": ["exchange traded funds (etfs)", "other  etfs"],
        "symbols": ["NIFTYBEES.NS", "BANKBEES.NS", "JUNIORBEES.NS", "LIQUIDBEES.NS"],
        "risk_level": "High (Market-Linked, Requires Demat)",
        "min_horizon_years": 5,
        "base_return_pct": 11.5,
        "names": {"en": "ETFs", "hi": "एक्सचेंज ट्रेडेड फंड (ETF)", "mr": "एक्सचेंज ट्रेडेड फंड (ETF)"},
        "sebi_rule": {
            "en": "Exchange-traded funds bought/sold live on NSE/BSE using a Demat account. Check liquidity & bid-ask spread before buying.",
            "hi": "शेयर बाजार (NSE/BSE) पर ट्रेड होने वाले फंड (Demat खाता आवश्यक)। खरीदते समय ट्रेडिंग वॉल्यूम देखें।",
            "mr": "शेअर बाजारात ट्रेड होणारे फंड (Demat खाते आवश्यक). खरेदीपूर्वी लिक्विडिटी तपासा.",
        },
        "tax_rule": "Equity ETF: LTCG 12.5% (>12M) / STCG 20% (<12M).",
    },
    {
        "id": "gold",
        "group": "other",
        "kind": "commodity_combo",
        "amfi_matchers": ["gold etf"],
        "symbols": ["GOLDBEES.NS", "SETFGOLD.NS"],
        "risk_level": "Moderate (Inflation & Crisis Hedge)",
        "min_horizon_years": 5,
        "base_return_pct": 8.5,
        "names": {"en": "Gold", "hi": "सोना (Gold ETF / SGB)", "mr": "सोने (Gold ETF / SGB)"},
        "sebi_rule": {
            "en": "Gold ETFs (SEBI-regulated, 99.5% purity backed) or Sovereign Gold Bonds (RBI). Useful as 5–10% portfolio hedge, not 100% allocation.",
            "hi": "SEBI-नियंत्रित Gold ETF या RBI Sovereign Gold Bond। पोर्टफोलियो में 5–10% सुरक्षा कवच के लिए उपयोगी।",
            "mr": "SEBI-नियंत्रित Gold ETF किंवा RBI SGB. पोर्टफोलिओमध्ये 5–10% संरक्षणासाठी उपयुक्त.",
        },
        "tax_rule": "Gold ETF/MF: LTCG 12.5% (>24M); STCG at slab rate (<24M).",
    },
    {
        "id": "silver",
        "group": "other",
        "kind": "commodity_combo",
        "amfi_matchers": ["silver etf"],
        "symbols": ["SILVERBEES.NS", "HDFCSILVER.NS"],
        "risk_level": "High (Industrial + Precious Metal)",
        "min_horizon_years": 5,
        "base_return_pct": 8.5,
        "names": {"en": "Silver", "hi": "चांदी (Silver ETF)", "mr": "चांदी (Silver ETF)"},
        "sebi_rule": {
            "en": "SEBI-regulated Silver ETFs track physical silver prices; more volatile than Gold due to industrial demand cycles.",
            "hi": "SEBI-नियंत्रित Silver ETF चांदी की कीमत पर चलते हैं; सोने से अधिक उतार-चढ़ाव रहता है।",
            "mr": "SEBI-नियंत्रित Silver ETF चांदीच्या किमतीवर आधारित असतात; सोन्यापेक्षा जास्त चढ-उतार असतात.",
        },
        "tax_rule": "Silver ETF: LTCG 12.5% (>24M); STCG at slab rate (<24M).",
    },
    {
        "id": "bonds",
        "group": "other",
        "kind": "fixed_income_ref",
        "amfi_matchers": ["gilt fund", "corporate bond fund"],
        "symbols": ["LIQUIDBEES.NS"],
        "risk_level": "Low to Moderate (Check Credit Rating)",
        "min_horizon_years": 3,
        "base_return_pct": 7.2,
        "names": {"en": "Bonds", "hi": "बॉन्ड्स (G-Sec / Corporate)", "mr": "बाँड्स (सरकारी / कॉर्पोरेट)"},
        "sebi_rule": {
            "en": "Government Securities (RBI Retail Direct) carry sovereign safety; corporate bonds carry credit/default risk — verify AAA/AA rating.",
            "hi": "सरकारी बॉन्ड (RBI Retail Direct) सबसे सुरक्षित हैं; कॉर्पोरेट बॉन्ड में AAA रेटिंग और डिफ़ॉल्ट जोखिम जांचें।",
            "mr": "सरकारी बाँड्स (RBI Retail Direct) सर्वात सुरक्षित असतात; कॉर्पोरेट बाँड्समध्ये AAA रेटिंग तपासा.",
        },
        "tax_rule": "Listed bond interest taxed at slab rate; LTCG 12.5% (>12M listed).",
    },
    {
        "id": "fd_rd",
        "group": "other",
        "kind": "statutory_fixed",
        "risk_level": "Very Low (DICGC ₹5L Insured)",
        "min_horizon_years": 1,
        "base_return_pct": 6.75,
        "names": {"en": "FD / RD", "hi": "FD / RD (बैंक जमा)", "mr": "FD / RD (बँक ठेव)"},
        "sebi_rule": {
            "en": "Scheduled bank Fixed/Recurring Deposits insured up to ₹5 Lakh per bank by DICGC (RBI subsidiary). Ideal for Emergency Fund.",
            "hi": "अनुसूचित बैंकों में FD/RD पर DICGC द्वारा प्रति बैंक ₹5 लाख तक बीमा। इमरजेंसी फंड के लिए उत्तम।",
            "mr": "बँकांमधील FD/RD वर DICGC अंतर्गत प्रति बँक ₹5 लाखांपर्यंत विमा संरक्षण. आपत्कालीन निधीसाठी उत्तम.",
        },
        "tax_rule": "Interest is fully taxable at your Income Tax Slab Rate (TDS if >₹40,000/yr, ₹50,000 seniors).",
    },
    {
        "id": "ppf",
        "group": "other",
        "kind": "statutory_fixed",
        "risk_level": "Sovereign Guaranteed (15Y Lock-in)",
        "min_horizon_years": 15,
        "base_return_pct": 7.1,
        "names": {"en": "PPF", "hi": "PPF (पब्लिक प्रोविडेंट फंड)", "mr": "PPF (सार्वजनिक भविष्य निर्वाह निधी)"},
        "sebi_rule": {
            "en": "Government of India backed 15-year scheme (min ₹500/yr, max ₹1.5 Lakh/yr). Current notified rate ~7.1% p.a. (reviewed quarterly by Ministry of Finance).",
            "hi": "भारत सरकार समर्थित 15-वर्षीय योजना (न्यूनतम ₹500, अधिकतम ₹1.5 लाख/वर्ष)। वर्तमान दर 7.1% (तिमाही समीक्षा)।",
            "mr": "भारत सरकार समर्थित 15 वर्षांची योजना (किमान ₹500, कमाल ₹1.5 लाख/वर्ष). सध्याचा दर 7.1%.",
        },
        "tax_rule": "EEE (Exempt-Exempt-Exempt): Interest & maturity are completely tax-free; 80C eligible in Old Regime.",
    },
    {
        "id": "nps",
        "group": "other",
        "kind": "statutory_nps",
        "risk_level": "Moderate to High (Age-60 Lock-in)",
        "min_horizon_years": 15,
        "base_return_pct": 9.5,
        "names": {"en": "NPS", "hi": "NPS (नेशनल पेंशन सिस्टम)", "mr": "NPS (नॅशनल पेन्शन सिस्टम)"},
        "sebi_rule": {
            "en": "PFRDA-regulated retirement pension account investing across Equity (E, max 75%), Corporate Bonds (C), and Govt Securities (G). Locked until age 60.",
            "hi": "PFRDA-नियंत्रित रिटायरमेंट पेंशन योजना। 60 वर्ष की आयु तक लॉक-इन (निकासी पर न्यूनतम 40% एन्युटी अनिवार्य)।",
            "mr": "PFRDA-नियंत्रित निवृत्ती पेन्शन योजना. वयाच्या 60 व्या वर्षापर्यंत लॉक-इन.",
        },
        "tax_rule": "60% lump-sum at age 60 is tax-free; 40% mandatory annuity is taxed as pension; extra 80CCD(1B) ₹50,000 deduction (Old Regime).",
    },
    {
        "id": "reits_invits",
        "group": "other",
        "kind": "nse_quotes",
        "symbols": ["EMBASSY.NS", "MINDSPACE.NS", "BIRET.NS", "INDIGRID.NS", "PGINVIT.NS"],
        "risk_level": "Moderate to High (Rate Sensitive)",
        "min_horizon_years": 5,
        "base_return_pct": 9.0,
        "names": {"en": "REITs / InvITs", "hi": "REITs / InvITs (रियल एस्टेट/इंफ्रा)", "mr": "REITs / InvITs (रिअल इस्टेट/पायाभूत)"},
        "sebi_rule": {
            "en": "SEBI-regulated listed trusts distributing >=90% of net distributable cash flows from commercial offices (REITs) or power/roads (InvITs).",
            "hi": "SEBI-नियंत्रित ट्रस्ट जो कमर्शियल ऑफिस (REITs) या पावर/सड़क परियोजनाओं (InvITs) से होने वाली आय का 90%+ बांटते हैं।",
            "mr": "SEBI-नियंत्रित ट्रस्ट जे व्यावसायिक इमारती (REITs) किंवा पायाभूत प्रकल्पांच्या उत्पन्नाचा 90%+ वाटा वितरीत करतात.",
        },
        "tax_rule": "Distributions split into Dividend, Interest (slab rate), and Capital Return; LTCG 12.5% (>12M).",
    },
    {
        "id": "international_funds",
        "group": "other",
        "kind": "amfi_mf",
        "amfi_matchers": ["fof overseas", "etfs investing overseas", "fund of funds investing overseas"],
        "risk_level": "Very High (Currency + Global Risk)",
        "min_horizon_years": 5,
        "base_return_pct": 10.5,
        "names": {"en": "International Funds", "hi": "अंतरराष्ट्रीय फंड", "mr": "आंतरराष्ट्रीय फंड"},
        "sebi_rule": {
            "en": "Invests in global equities (US S&P 500, Nasdaq, Global). Subject to RBI overseas investment cap ($7B industry limit) and USD/INR currency swings.",
            "hi": "विदेशी शेयर बाजारों में निवेश। RBI विदेशी निवेश सीमा के कारण कई बार नए SIP बंद हो सकते हैं, साथ ही डॉलर/रुपया जोखिम भी रहता है।",
            "mr": "परदेशी शेअर बाजारात गुंतवणूक. RBI मर्यादेमुळे काहीवेळा नवीन गुंतवणूक थांबू शकते व चलन जोखीम असते.",
        },
        "tax_rule": "Overseas FoFs held >24M qualify for 12.5% LTCG (post Finance Act 2024 rules; verify specific scheme status).",
    },
]

CATEGORY_MAP = {c["id"]: c for c in CATEGORIES}


def list_all_categories(lang: LanguageCode = "hi") -> list[dict[str, Any]]:
    return [
        {
            "id": c["id"],
            "group": c["group"],
            "name": c["names"].get(lang, c["names"]["en"]),
            "name_en": c["names"]["en"],
            "risk_level": c["risk_level"],
            "min_horizon_years": c["min_horizon_years"],
            "sebi_rule": c["sebi_rule"].get(lang, c["sebi_rule"]["en"]),
            "tax_rule": c["tax_rule"],
        }
        for c in CATEGORIES
    ]


def _compute_mf_holdings_and_overlap(
    db: Session,
    scheme_codes: list[str],
    proposed_amount_inr: float,
) -> dict[str, Any]:
    """Compute real company-wise allocation, look-through exposure, and overlap ONLY from verified DB disclosures."""
    rows = (
        db.query(MutualFundPortfolioHolding)
        .filter(MutualFundPortfolioHolding.scheme_code.in_(scheme_codes))
        .all()
    )
    if not rows:
        return {
            "status": "DATA_UNAVAILABLE",
            "message": "DATA UNAVAILABLE — Official AMC monthly stock-level portfolio disclosures have not been imported for these schemes yet. Zero holdings were fabricated.",
            "per_scheme": {},
            "look_through_exposure": [],
            "overlapping_holdings": [],
            "multi_cap_sebi_check": {},
        }

    per_scheme: dict[str, list[dict[str, Any]]] = {}
    company_schemes: dict[str, dict[str, Any]] = {}
    bucket_totals: dict[str, dict[str, float]] = {}

    for r in rows:
        per_scheme.setdefault(r.scheme_code, []).append(
            {
                "company_name": r.company_name,
                "symbol": r.symbol,
                "isin": r.isin,
                "market_cap_bucket": r.market_cap_bucket,
                "sector": r.sector,
                "allocation_pct": round(r.allocation_pct, 2),
                "source_url": r.source_url,
                "disclosure_date": r.disclosure_date,
            }
        )
        key = (r.symbol or r.company_name).upper().strip()
        cs = company_schemes.setdefault(
            key,
            {
                "company_name": r.company_name,
                "symbol": r.symbol,
                "market_cap_bucket": r.market_cap_bucket,
                "sector": r.sector,
                "schemes": {},
            },
        )
        cs["schemes"][r.scheme_code] = round(r.allocation_pct, 2)

        bt = bucket_totals.setdefault(r.scheme_code, {"Large Cap": 0.0, "Mid Cap": 0.0, "Small Cap": 0.0, "Other": 0.0})
        if r.market_cap_bucket in bt:
            bt[r.market_cap_bucket] += r.allocation_pct
        else:
            bt["Other"] += r.allocation_pct

    # Look-through exposure assuming equal split across schemes with verified holdings
    active_schemes = list(per_scheme.keys())
    per_fund_amount = proposed_amount_inr / max(1, len(active_schemes))
    look_through = []
    overlapping = []

    for key, info in company_schemes.items():
        total_inr = sum(per_fund_amount * (pct / 100.0) for pct in info["schemes"].values())
        avg_pct = sum(info["schemes"].values()) / max(1, len(active_schemes))
        entry = {
            "company_name": info["company_name"],
            "symbol": info["symbol"],
            "market_cap_bucket": info["market_cap_bucket"],
            "sector": info["sector"],
            "average_allocation_pct": round(avg_pct, 2),
            "estimated_lookthrough_inr": round(total_inr, 2),
            "held_in_schemes_count": len(info["schemes"]),
            "scheme_weights": info["schemes"],
        }
        look_through.append(entry)
        if len(info["schemes"]) > 1:
            overlapping.append(entry)

    look_through.sort(key=lambda x: x["estimated_lookthrough_inr"], reverse=True)
    overlapping.sort(key=lambda x: x["held_in_schemes_count"], reverse=True)

    # SEBI Multi Cap 25/25/25 check
    sebi_check = {}
    for sc, b in bucket_totals.items():
        compliant = b["Large Cap"] >= 25.0 and b["Mid Cap"] >= 25.0 and b["Small Cap"] >= 25.0
        sebi_check[sc] = {
            "large_cap_pct": round(b["Large Cap"], 2),
            "mid_cap_pct": round(b["Mid Cap"], 2),
            "small_cap_pct": round(b["Small Cap"], 2),
            "meets_sebi_25_25_25_rule": compliant,
        }

    return {
        "status": "VERIFIED_AMC_DISCLOSURE",
        "per_scheme": per_scheme,
        "look_through_exposure": look_through[:25],
        "overlapping_holdings": overlapping[:20],
        "multi_cap_sebi_check": sebi_check,
    }


def _evaluate_personal_suitability(
    db: Session,
    owner_id: str,
    cat: dict[str, Any],
    horizon_years: int,
    lang: LanguageCode,
) -> dict[str, Any]:
    profile = db.query(FinancialProfile).filter(FinancialProfile.owner_id == owner_id).first()
    holdings = db.query(PortfolioHolding).filter(PortfolioHolding.owner_id == owner_id).all()

    ef_status = None
    profile_warnings: list[str] = []
    if profile and profile.monthly_expenses_inr:
        ef_status = check_emergency_fund(
            profile.monthly_expenses_inr or 0.0,
            profile.loans_emi_monthly_inr or 0.0,
            profile.emergency_fund_inr or 0.0,
        )
        if ef_status["status"] == "CRITICAL_SHORTFALL" and cat["min_horizon_years"] >= 5:
            profile_warnings.append(
                _t(
                    lang,
                    f"चेतावनी: आपका इमरजेंसी फंड केवल {ef_status['months_covered']} महीने का है। पहले 6 महीने का सुरक्षा फंड बनाएं।",
                    f"इशारा: तुमचा आपत्कालीन निधी फक्त {ef_status['months_covered']} महिन्यांचा आहे. आधी 6 महिन्यांचा निधी तयार करा.",
                    f"Warning: Your emergency fund covers only {ef_status['months_covered']} months. Build 6 months safety buffer before high-risk investing.",
                )
            )
    else:
        profile_warnings.append(
            _t(
                lang,
                "मेरी वित्तीय प्रोफ़ाइल में आय, खर्च और इमरजेंसी फंड भरें ताकि सटीक उपयुक्तता जांच हो सके।",
                "अचूक उपयुक्तता तपासणीसाठी 'माझे आर्थिक प्रोफाइल' मध्ये उत्पन्न व खर्च भरा.",
                "Complete My Financial Profile (income, expenses, emergency fund) for exact personal suitability checks.",
            )
        )

    risk_tol = str(profile.risk_tolerance).lower() if profile and profile.risk_tolerance else ""
    if risk_tol == "conservative" and cat["min_horizon_years"] >= 5:
        profile_warnings.append(
            _t(
                lang,
                "आपकी जोखिम क्षमता 'सुरक्षित (Conservative)' है; यह श्रेणी अधिक उतार-चढ़ाव वाली है।",
                "तुमची जोखीम क्षमता 'सुरक्षित (Conservative)' आहे; या श्रेणीत जास्त चढ-उतार असतात.",
                "Your risk tolerance is Conservative; this equity/market-linked category carries high short-term volatility.",
            )
        )
    if horizon_years < cat["min_horizon_years"]:
        profile_warnings.append(
            _t(
                lang,
                f"अवधि चेतावनी: इस श्रेणी के लिए कम से कम {cat['min_horizon_years']} वर्ष का समय सुरक्षित माना जाता है (आपकी अवधि: {horizon_years} वर्ष)।",
                f"कालावधी इशारा: या श्रेणीसाठी किमान {cat['min_horizon_years']} वर्षे मुदत योग्य मानली जाते (तुमची मुदत: {horizon_years} वर्षे).",
                f"Horizon mismatch: Recommended >= {cat['min_horizon_years']} years for this category (selected: {horizon_years} years).",
            )
        )

    suitable = len([w for w in profile_warnings if "Warning" in w or "चेतावनी" in w or "इशारा" in w or "mismatch" in w]) == 0
    return {
        "is_suitable": suitable,
        "emergency_fund_assessment": ef_status,
        "recorded_holdings_count": len(holdings),
        "warnings": profile_warnings,
    }


def _personal_calculator_scenarios(
    monthly_amount_inr: float,
    lump_sum_inr: float,
    horizon_years: int,
    base_return_pct: float,
    asset_tax_kind: str,
) -> dict[str, Any]:
    """Generate deterministic Monthly SIP + Lump-Sum + Inflation + Tax scenarios (assumptions only)."""
    sip_scen = (
        calculate_sip_scenarios(monthly_amount_inr, horizon_years, base_return_pct=base_return_pct, inflation_pct=6.0)
        if monthly_amount_inr > 0
        else None
    )

    lump_scenarios = []
    if lump_sum_inr > 0:
        for label, rate in [
            ("Bear / Stress Assumption", max(2.0, base_return_pct - 6.0)),
            ("Conservative Assumption", max(4.0, base_return_pct - 3.0)),
            ("Base Assumption", base_return_pct),
            ("Optimistic Assumption", min(18.0, base_return_pct + 3.0)),
        ]:
            ci = calculate_compound_interest(lump_sum_inr, rate, horizon_years, compounding_frequency=1)
            gain = max(0.0, ci["maturity_amount_inr"] - lump_sum_inr)
            tax = estimate_indian_tax(asset_tax_kind, gain, holding_months=horizon_years * 12)
            post_tax = lump_sum_inr + tax["net_post_tax_gain_inr"]
            real_val = post_tax / ((1.06) ** horizon_years)
            lump_scenarios.append(
                {
                    "scenario": label,
                    "assumed_annual_return_pct": round(rate, 2),
                    "invested_inr": round(lump_sum_inr, 2),
                    "estimated_gross_value_inr": ci["maturity_amount_inr"],
                    "estimated_tax_inr": tax["total_estimated_tax_inr"],
                    "estimated_post_tax_value_inr": round(post_tax, 2),
                    "inflation_adjusted_real_value_inr": round(real_val, 2),
                }
            )

    return {
        "monthly_sip_inr": round(monthly_amount_inr, 2),
        "lump_sum_inr": round(lump_sum_inr, 2),
        "horizon_years": horizon_years,
        "sip_scenarios": sip_scen,
        "lump_sum_scenarios": lump_scenarios,
        "disclaimer": "All return numbers are mathematical assumptions for planning, NEVER guaranteed returns.",
    }


async def research_category(
    db: Session,
    owner_id: str,
    category_id: str,
    monthly_amount_inr: float = 5000.0,
    lump_sum_inr: float = 50000.0,
    horizon_years: int = 7,
    lang: LanguageCode = "hi",
) -> dict[str, Any]:
    """Full end-to-end real research pipeline for any of the 22 investment categories."""
    cat = CATEGORY_MAP.get(category_id)
    if not cat:
        raise ValueError(f"Unknown investment category: {category_id}")

    now_iso = _now_iso()
    suitability = _evaluate_personal_suitability(db, owner_id, cat, horizon_years, lang)
    tax_kind = "fd" if cat["id"] in {"debt", "fd_rd", "bonds", "ppf"} else ("gold" if cat["id"] in {"gold", "silver"} else "equity_mf")
    calculator = _personal_calculator_scenarios(
        monthly_amount_inr,
        lump_sum_inr,
        horizon_years,
        cat["base_return_pct"],
        tax_kind,
    )

    candidates: list[dict[str, Any]] = []
    unsuitable_or_risky: list[dict[str, Any]] = []
    comparison_summary: dict[str, Any] = {}
    holdings_analysis: dict[str, Any] = {"status": "NOT_APPLICABLE"}
    provenance_list: list[dict[str, Any]] = []
    data_status = "VERIFIED_LIVE"

    kind = cat["kind"]

    if kind in {"amfi_mf", "etf_combo", "commodity_combo", "fixed_income_ref"}:
        amfi_res = await search_amfi_mutual_funds(query="", allow_demo_fallback=False, limit=15000)
        if amfi_res.get("verification_status") == "DATA_UNAVAILABLE":
            data_status = "DATA_UNAVAILABLE"
        else:
            all_items = amfi_res.get("items") or []
            matchers = [m.lower() for m in cat.get("amfi_matchers", [])]
            matched_cat = [
                s for s in all_items
                if any(m in (s.get("category") or "").lower() for m in matchers)
            ]

            direct_growth = [s for s in matched_cat if s.get("plan_type") == "Direct" and s.get("option_type") == "Growth"]
            regular_or_idcw = [s for s in matched_cat if not (s.get("plan_type") == "Direct" and s.get("option_type") == "Growth")]

            for bad in regular_or_idcw[:4]:
                unsuitable_or_risky.append(
                    {
                        "name": bad["scheme_name"],
                        "code": bad["scheme_code"],
                        "reason": _t(
                            lang,
                            f"{bad['plan_type']} / {bad['option_type']} प्लान में अतिरिक्त कमीशन या डिविडेंड टैक्स नुकसान होता है; Direct-Growth बेहतर रहता है।",
                            f"{bad['plan_type']} / {bad['option_type']} प्लॅनमध्ये जास्त कमिशन किंवा कर लागतो; Direct-Growth अधिक योग्य असते.",
                            f"{bad['plan_type']} / {bad['option_type']} variant incurs higher distributor fees or dividend tax drag compared to Direct-Growth.",
                        ),
                    }
                )

            # Deeply analyze up to 6 representative Direct-Growth schemes via real MFapi.in historical NAVs
            top_schemes = direct_growth[:6] if direct_growth else matched_cat[:5]
            if top_schemes:
                raw_histories = await asyncio.gather(*(fetch_mfapi_scheme_history_safe(s["scheme_code"]) for s in top_schemes))
                analyzed = [analyze_mf_scheme_payload(r) for r in raw_histories]
                valid_analyzed = [a for a in analyzed if a.get("verification_status") != "DATA_UNAVAILABLE"]
                if valid_analyzed:
                    comparison_summary = compare_mutual_funds(valid_analyzed)
                    rank_map = {c["scheme_code"]: idx + 1 for idx, c in enumerate(comparison_summary.get("compared", []))}
                    for a in valid_analyzed:
                        rank = rank_map.get(a["scheme_code"], 99)
                        candidates.append(
                            {
                                "rank": rank,
                                "code": a["scheme_code"],
                                "name": a["scheme_name"],
                                "amc": a["amc"],
                                "plan_type": a["plan_type"],
                                "option_type": a["option_type"],
                                "nav_inr": a["nav_inr"],
                                "nav_date": a["nav_date"],
                                "cagr_1y_pct": a["returns"].get("cagr_1y_pct"),
                                "cagr_3y_pct": a["returns"].get("cagr_3y_pct"),
                                "cagr_5y_pct": a["returns"].get("cagr_5y_pct"),
                                "sharpe_ratio": a["risk_metrics"].get("sharpe_ratio"),
                                "max_drawdown_pct": a["risk_metrics"].get("max_drawdown_pct"),
                                "std_dev_pct": a["risk_metrics"].get("std_dev_pct"),
                                "riskometer": a["risk_metrics"].get("riskometer"),
                                "expense_ratio": a["factsheet_disclosures"].get("expense_ratio_pct"),
                                "why_consider": "; ".join(a.get("supporting_evidence") or ["AMFI Direct-Growth scheme with verified NAV history."]),
                                "weaknesses": "; ".join(a.get("opposing_evidence") or ["Check AMC monthly factsheet for expense ratio & stock holdings."]),
                                "source_url": a["provenance"].get("source_url"),
                                "data_date": a["provenance"].get("data_date"),
                                "retrieval_timestamp": a["provenance"].get("retrieval_timestamp"),
                            }
                        )
                    candidates.sort(key=lambda x: x["rank"])
                    holdings_analysis = _compute_mf_holdings_and_overlap(
                        db,
                        [c["code"] for c in candidates],
                        lump_sum_inr if lump_sum_inr > 0 else monthly_amount_inr,
                    )
                    provenance_list.append(
                        {
                            "source_name": "AMFI Daily NAV + MFapi Historical NAV",
                            "source_url": AMFI_NAV_URL,
                            "data_date": amfi_res.get("data_date"),
                            "retrieval_timestamp": now_iso,
                            "total_schemes_in_category": len(matched_cat),
                        }
                    )

    if kind in {"nse_stocks", "etf_combo", "commodity_combo", "nse_quotes"}:
        syms = cat.get("symbols", [])
        if syms:
            if kind == "nse_stocks":
                analyses = await asyncio.gather(*(research_and_persist_company(db, s) for s in syms[:5]))
                for a in analyses:
                    if a.get("verification_status") == "DATA_UNAVAILABLE":
                        continue
                    f = a.get("fundamentals") or {}
                    candidates.append(
                        {
                            "rank": len(candidates) + 1,
                            "code": a["symbol"],
                            "name": a["company_name"],
                            "price_inr": a["current_price_inr"],
                            "pe_ratio": f.get("pe_ratio"),
                            "roe_pct": f.get("roe_pct"),
                            "debt_to_equity": f.get("debt_to_equity"),
                            "classification": a["classification"],
                            "why_consider": "; ".join(a.get("supporting_evidence")[:2]),
                            "weaknesses": "; ".join(a.get("opposing_evidence")[:2]),
                            "source_url": a["provenance"].get("source_url"),
                            "data_date": a["provenance"].get("data_date"),
                            "retrieval_timestamp": a["provenance"].get("retrieval_timestamp"),
                        }
                    )
                if candidates:
                    data_status = "VERIFIED_LIVE"
            else:
                quotes = await asyncio.gather(*(fetch_stock_quote(s, allow_demo_fallback=False) for s in syms))
                for q in quotes:
                    if q.get("update_status") == "LIVE":
                        candidates.append(
                            {
                                "rank": len(candidates) + 1,
                                "code": q["symbol"],
                                "name": q["name"],
                                "price_inr": q["price_inr"],
                                "day_change_pct": q.get("day_change_pct"),
                                "52w_high_inr": q.get("52w_high_inr"),
                                "52w_low_inr": q.get("52w_low_inr"),
                                "why_consider": f"NSE-listed {cat['names']['en']} instrument with live exchange price discovery.",
                                "weaknesses": "Check NSE daily trading volume & bid-ask spread before placing limit orders.",
                                "source_url": q.get("source_url"),
                                "data_date": q.get("data_date"),
                                "retrieval_timestamp": q.get("retrieval_timestamp"),
                            }
                        )
                if candidates:
                    data_status = "VERIFIED_LIVE"

    if kind in {"statutory_fixed", "statutory_nps"}:
        data_status = "OFFICIAL_STATUTORY_RULES"
        source_url = (
            "https://www.nsiindia.gov.in" if cat["id"] == "ppf"
            else ("https://www.npstrust.org.in" if cat["id"] == "nps" else "https://www.rbi.org.in")
        )
        candidates.append(
            {
                "rank": 1,
                "code": cat["id"].upper(),
                "name": cat["names"]["en"],
                "indicative_rate_pct": cat["base_return_pct"],
                "why_consider": cat["sebi_rule"]["en"],
                "weaknesses": "Fixed/lock-in terms apply; interest on FD/RD is taxed at slab rate.",
                "source_url": source_url,
                "data_date": "STATUTORY_BENCHMARK",
                "retrieval_timestamp": now_iso,
            }
        )
        provenance_list.append(
            {
                "source_name": "Official Government / RBI / PFRDA Statutory Framework",
                "source_url": source_url,
                "data_date": "STATUTORY_BENCHMARK",
                "retrieval_timestamp": now_iso,
            }
        )

    # Units vs individual stocks beginner notice (especially highlighted for Multi Cap & all MFs)
    units_notice = None
    if cat["group"] == "mutual_funds" or cat["id"] == "international_funds":
        units_notice = _t(
            lang,
            "महत्वपूर्ण स्पष्टीकरण: म्यूचुअल फंड में निवेश करने पर आप फंड की 'यूनिट्स (Units)' खरीदते हैं, सीधे किसी एक कंपनी के शेयर नहीं। फंड मैनेजर SEBI नियमों के तहत कई कंपनियों में निवेश करता है।",
            "महत्त्वाचे स्पष्टीकरण: म्युच्युअल फंडमध्ये गुंतवणूक करताना तुम्ही फंडाचे 'युनिट्स (Units)' खरेदी करता, थेट वैयक्तिक कंपन्यांचे शेअर्स नाही.",
            "Important Beginner Rule: In mutual funds, you buy fund UNITS—not individual underlying stocks directly. Your money gets pooled across companies managed under SEBI rules.",
        )

    return {
        "category": {
            "id": cat["id"],
            "group": cat["group"],
            "name": cat["names"].get(lang, cat["names"]["en"]),
            "name_en": cat["names"]["en"],
            "risk_level": cat["risk_level"],
            "min_horizon_years": cat["min_horizon_years"],
            "sebi_rule": cat["sebi_rule"].get(lang, cat["sebi_rule"]["en"]),
            "tax_rule": cat["tax_rule"],
        },
        "data_status": data_status if (candidates or kind in {"statutory_fixed", "statutory_nps"}) else "DATA_UNAVAILABLE",
        "units_vs_stocks_explanation": units_notice,
        "candidates": candidates,
        "comparison": comparison_summary,
        "unsuitable_or_risky_options": unsuitable_or_risky,
        "underlying_holdings_and_overlap": holdings_analysis,
        "personal_suitability": suitability,
        "personal_investment_calculator": calculator,
        "provenance": provenance_list,
        "generated_at": now_iso,
    }


async def fetch_mfapi_scheme_history_safe(scheme_code: str) -> dict[str, Any]:
    from app.data.sources import fetch_mfapi_scheme_history
    return await fetch_mfapi_scheme_history(scheme_code)
