"""Free, legal Indian financial data adapters with strict provenance and freshness tracking.

Rules enforced:
- Every verified data point records: source_url, publication_date, data_date, retrieval_timestamp,
  update_status, reliability_status, and verification_status.
- Never invent missing financial information. If data cannot be verified, report DATA UNAVAILABLE.
- Never present simulated or educational data as real market data.
"""

from __future__ import annotations

import csv
import io
from datetime import datetime, timezone
from typing import Any, Optional

import httpx

AMFI_NAV_URL = "https://www.amfiindia.com/spages/NAVAll.txt"
MFAPI_SCHEME_URL = "https://api.mfapi.in/mf/{scheme_code}"
NSE_EQUITY_MASTER_URL = "https://nsearchives.nseindia.com/content/equities/EQUITY_L.csv"
YAHOO_CHART_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
YAHOO_QUOTE_SUMMARY_URL = "https://query1.finance.yahoo.com/v10/finance/quoteSummary/{symbol}"

BROWSER_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/json,text/plain,text/csv,*/*",
}

_AMFI_CACHE: dict[str, Any] = {"fetched_at": None, "schemes": []}
_NSE_MASTER_CACHE: dict[str, Any] = {"fetched_at": None, "companies": []}
_YAHOO_CRUMB_CACHE: dict[str, Any] = {"fetched_at": None, "crumb": None, "cookies": None}

# Explicitly labeled educational reference dataset ONLY for Paper Trading & offline beginner learning UI
DEMO_EDUCATIONAL_STOCKS: dict[str, dict[str, Any]] = {
    "TCS.NS": {
        "symbol": "TCS.NS",
        "name": "Tata Consultancy Services Ltd (Demo Reference)",
        "exchange": "NSE",
        "sector": "IT Services",
        "price_inr": 3950.0,
        "pe_ratio": 29.4,
        "roe_pct": 51.2,
        "debt_to_equity": 0.08,
        "dividend_yield_pct": 1.45,
        "market_cap_category": "Large Cap",
        "52w_high_inr": 4592.0,
        "52w_low_inr": 3591.0,
    },
    "HDFCBANK.NS": {
        "symbol": "HDFCBANK.NS",
        "name": "HDFC Bank Ltd (Demo Reference)",
        "exchange": "NSE",
        "sector": "Banking & Finance",
        "price_inr": 1720.0,
        "pe_ratio": 19.1,
        "roe_pct": 16.8,
        "debt_to_equity": 0.0,
        "dividend_yield_pct": 1.15,
        "market_cap_category": "Large Cap",
        "52w_high_inr": 1880.0,
        "52w_low_inr": 1363.0,
    },
    "RELIANCE.NS": {
        "symbol": "RELIANCE.NS",
        "name": "Reliance Industries Ltd (Demo Reference)",
        "exchange": "NSE",
        "sector": "Energy, Retail & Telecom",
        "price_inr": 1285.0,
        "pe_ratio": 24.8,
        "roe_pct": 9.8,
        "debt_to_equity": 0.41,
        "dividend_yield_pct": 0.39,
        "market_cap_category": "Large Cap",
        "52w_high_inr": 1608.0,
        "52w_low_inr": 1193.0,
    },
    "INFY.NS": {
        "symbol": "INFY.NS",
        "name": "Infosys Ltd (Demo Reference)",
        "exchange": "NSE",
        "sector": "IT Services",
        "price_inr": 1860.0,
        "pe_ratio": 27.6,
        "roe_pct": 31.8,
        "debt_to_equity": 0.09,
        "dividend_yield_pct": 2.1,
        "market_cap_category": "Large Cap",
        "52w_high_inr": 2006.0,
        "52w_low_inr": 1358.0,
    },
    "ITC.NS": {
        "symbol": "ITC.NS",
        "name": "ITC Ltd (Demo Reference)",
        "exchange": "NSE",
        "sector": "FMCG & Diversified",
        "price_inr": 468.0,
        "pe_ratio": 28.1,
        "roe_pct": 28.5,
        "debt_to_equity": 0.01,
        "dividend_yield_pct": 2.95,
        "market_cap_category": "Large Cap",
        "52w_high_inr": 528.0,
        "52w_low_inr": 399.0,
    },
    "GOLDBEES.NS": {
        "symbol": "GOLDBEES.NS",
        "name": "Nippon India ETF Gold BeES (Demo Reference)",
        "exchange": "NSE",
        "sector": "Gold ETF",
        "price_inr": 64.5,
        "pe_ratio": None,
        "roe_pct": None,
        "debt_to_equity": 0.0,
        "dividend_yield_pct": 0.0,
        "market_cap_category": "Commodity ETF",
        "52w_high_inr": 69.0,
        "52w_low_inr": 51.0,
    },
}

DEMO_EDUCATIONAL_FUNDS: list[dict[str, Any]] = [
    {
        "scheme_code": "120716",
        "scheme_name": "UTI Nifty 50 Index Fund - Direct Growth (Demo Reference)",
        "category": "Index Fund (Large Cap)",
        "nav_inr": 162.45,
        "expense_ratio_pct": 0.18,
        "cagr_3y_pct": 13.8,
        "cagr_5y_pct": 15.2,
        "risk_label": "Very High (Equity)",
    },
    {
        "scheme_code": "122639",
        "scheme_name": "Parag Parikh Flexi Cap Fund - Direct Growth (Demo Reference)",
        "category": "Flexi Cap",
        "nav_inr": 84.12,
        "expense_ratio_pct": 0.62,
        "cagr_3y_pct": 17.4,
        "cagr_5y_pct": 21.6,
        "risk_label": "Very High (Equity)",
    },
]

DEMO_MACRO_INDICATORS: dict[str, Any] = {
    "rbi_repo_rate_pct": 6.50,
    "india_cpi_inflation_pct": 5.2,
    "india_10y_gsec_yield_pct": 6.85,
    "nifty50_historical_annual_returns_pct": [12.0, -3.0, 28.6, 13.5, 14.9, 24.1, 4.3, 20.0, 8.8, 11.5],
    "upcoming_ipos_reference": [
        {
            "company": "Educational IPO Checklist Example (Verify via SEBI DRHP)",
            "status": "EDUCATIONAL_GUIDE",
            "checklist": [
                "Check SEBI DRHP filing on sebi.gov.in",
                "Verify company profitability for last 3 years",
                "Compare P/E valuation against listed peers",
                "Avoid Grey Market Premium (GMP) rumors",
            ],
        }
    ],
}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _normalize_indian_symbol(symbol: str) -> str:
    s = symbol.strip().upper()
    if "." not in s and not s.startswith("^"):
        return f"{s}.NS"
    return s


def _raw_val(val: Any) -> Optional[float]:
    if isinstance(val, dict):
        v = val.get("raw")
        return float(v) if isinstance(v, (int, float)) else None
    if isinstance(val, (int, float)):
        return float(val)
    return None


async def _get_yahoo_crumb(client: httpx.AsyncClient) -> Optional[str]:
    now = datetime.now(timezone.utc)
    cached_at = _YAHOO_CRUMB_CACHE.get("fetched_at")
    if cached_at and _YAHOO_CRUMB_CACHE.get("crumb") and _YAHOO_CRUMB_CACHE.get("cookies") and (now - cached_at).total_seconds() < 1800:
        client.cookies.update(_YAHOO_CRUMB_CACHE["cookies"])
        return _YAHOO_CRUMB_CACHE["crumb"]
    try:
        await client.get("https://fc.yahoo.com", timeout=6.0)
        cr = await client.get("https://query1.finance.yahoo.com/v1/test/getcrumb", timeout=6.0)
        if cr.status_code == 200 and cr.text and "<" not in cr.text:
            crumb = cr.text.strip()
            _YAHOO_CRUMB_CACHE["fetched_at"] = now
            _YAHOO_CRUMB_CACHE["crumb"] = crumb
            _YAHOO_CRUMB_CACHE["cookies"] = client.cookies
            return crumb
    except Exception:
        return None
    return None


async def fetch_stock_quote(symbol: str, allow_demo_fallback: bool = False) -> dict[str, Any]:
    """Fetch verified public quote for an Indian NSE/BSE symbol. Never invents live numbers."""
    norm = _normalize_indian_symbol(symbol)
    now_iso = _now_iso()
    source_url = YAHOO_CHART_URL.format(symbol=norm)

    try:
        async with httpx.AsyncClient(timeout=8.0, follow_redirects=True, headers=BROWSER_HEADERS) as client:
            resp = await client.get(source_url, params={"range": "5d", "interval": "1d"})
            if resp.status_code == 200:
                data = resp.json()
                result = (data.get("chart", {}).get("result") or [None])[0]
                if result:
                    meta = result.get("meta", {})
                    price = meta.get("regularMarketPrice")
                    prev_close = meta.get("chartPreviousClose") or meta.get("previousClose")
                    mkt_time = meta.get("regularMarketTime")
                    data_date = (
                        datetime.fromtimestamp(mkt_time, tz=timezone.utc).strftime("%Y-%m-%d")
                        if isinstance(mkt_time, (int, float))
                        else now_iso[:10]
                    )
                    if price is not None:
                        change_pct = ((price - prev_close) / prev_close * 100.0) if prev_close else 0.0
                        return {
                            "symbol": norm,
                            "name": meta.get("longName") or meta.get("shortName") or norm,
                            "exchange": meta.get("exchangeName", "NSE"),
                            "currency": meta.get("currency", "INR"),
                            "price_inr": round(float(price), 2),
                            "previous_close_inr": round(float(prev_close), 2) if prev_close else None,
                            "day_change_pct": round(float(change_pct), 2),
                            "52w_high_inr": meta.get("fiftyTwoWeekHigh"),
                            "52w_low_inr": meta.get("fiftyTwoWeekLow"),
                            "source": f"Public Exchange Feed ({norm})",
                            "source_url": source_url,
                            "publication_date": data_date,
                            "data_date": data_date,
                            "retrieval_timestamp": now_iso,
                            "timestamp": now_iso,
                            "update_status": "LIVE",
                            "reliability_status": "PUBLIC_MARKET_FEED",
                            "verification_status": "VERIFIED_PUBLIC_QUOTE",
                            "is_live": True,
                        }
    except Exception as exc:
        err_msg = str(exc)
    else:
        err_msg = "Symbol not found in public exchange feed."

    if allow_demo_fallback and norm in DEMO_EDUCATIONAL_STOCKS:
        demo = dict(DEMO_EDUCATIONAL_STOCKS[norm])
        demo.update(
            {
                "source": "MY WEALTH AI Offline Educational Reference Dataset (NOT LIVE MARKET DATA)",
                "source_url": "internal://demo-educational-reference",
                "publication_date": "STATIC",
                "data_date": "STATIC",
                "retrieval_timestamp": now_iso,
                "timestamp": now_iso,
                "update_status": "DEMO_EDUCATIONAL",
                "reliability_status": "STATIC_EDUCATIONAL_REFERENCE",
                "verification_status": "NON_LIVE_DEMO",
                "is_live": False,
                "notice": f"Live feed unavailable ({err_msg}). Showing clearly labeled educational reference data.",
            }
        )
        return demo

    return {
        "symbol": norm,
        "name": norm,
        "price_inr": None,
        "source": "Public Exchange Feed",
        "source_url": source_url,
        "publication_date": None,
        "data_date": None,
        "retrieval_timestamp": now_iso,
        "timestamp": now_iso,
        "update_status": "UNAVAILABLE",
        "reliability_status": "OFFLINE_OR_UNREACHABLE",
        "verification_status": "DATA_UNAVAILABLE",
        "is_live": False,
        "error": f"DATA UNAVAILABLE: Live market price unreachable ({err_msg}).",
    }


async def fetch_yahoo_company_bundle(symbol: str) -> dict[str, Any]:
    """Fetch verified 5Y price history + financial statements + governance holders for NSE/BSE symbol."""
    norm = _normalize_indian_symbol(symbol)
    now_iso = _now_iso()
    chart_url = YAHOO_CHART_URL.format(symbol=norm)
    summary_url = YAHOO_QUOTE_SUMMARY_URL.format(symbol=norm)
    modules = (
        "assetProfile,financialData,defaultKeyStatistics,summaryDetail,"
        "incomeStatementHistory,balanceSheetHistory,cashflowStatementHistory,majorHoldersBreakdown"
    )

    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True, headers=BROWSER_HEADERS) as client:
            chart_resp = await client.get(chart_url, params={"range": "5y", "interval": "1mo"})
            chart_data = chart_resp.json() if chart_resp.status_code == 200 else {}
            chart_res = (chart_data.get("chart", {}).get("result") or [None])[0]

            crumb = await _get_yahoo_crumb(client)
            summary_res = None
            if crumb:
                qs_resp = await client.get(
                    summary_url,
                    params={"modules": modules, "crumb": crumb},
                )
                if qs_resp.status_code == 200:
                    qs_json = qs_resp.json()
                    summary_res = (qs_json.get("quoteSummary", {}).get("result") or [None])[0]

            if not chart_res and not summary_res:
                return {
                    "symbol": norm,
                    "verification_status": "DATA_UNAVAILABLE",
                    "source_url": summary_url,
                    "retrieval_timestamp": now_iso,
                    "error": "DATA UNAVAILABLE: Exchange/fundamental endpoints returned no data for this symbol.",
                }

            return {
                "symbol": norm,
                "chart_result": chart_res or {},
                "summary_result": summary_res or {},
                "source_url": f"{chart_url} | {summary_url}",
                "retrieval_timestamp": now_iso,
                "verification_status": "VERIFIED_PUBLIC_FILING_AND_EXCHANGE" if summary_res else "VERIFIED_PRICE_ONLY",
            }
    except Exception as exc:
        return {
            "symbol": norm,
            "verification_status": "DATA_UNAVAILABLE",
            "source_url": summary_url,
            "retrieval_timestamp": now_iso,
            "error": f"DATA UNAVAILABLE: {exc}",
        }


async def fetch_nse_equity_directory(force_refresh: bool = False) -> dict[str, Any]:
    """Fetch official NSE listed equity master CSV (EQUITY_L.csv)."""
    now = datetime.now(timezone.utc)
    now_iso = now.isoformat()
    cached_at = _NSE_MASTER_CACHE.get("fetched_at")
    companies: list[dict[str, Any]] = _NSE_MASTER_CACHE.get("companies", [])
    fetch_error: Optional[str] = None

    if force_refresh or not companies or not cached_at or (now - cached_at).total_seconds() > 86400:
        try:
            async with httpx.AsyncClient(timeout=12.0, follow_redirects=True, headers=BROWSER_HEADERS) as client:
                resp = await client.get(NSE_EQUITY_MASTER_URL)
                if resp.status_code == 200 and "SYMBOL" in resp.text[:200]:
                    reader = csv.DictReader(io.StringIO(resp.text))
                    parsed: list[dict[str, Any]] = []
                    for row in reader:
                        sym = (row.get("SYMBOL") or "").strip().upper()
                        name = (row.get("NAME OF COMPANY") or "").strip()
                        if not sym or not name:
                            continue
                        fv_raw = (row.get(" FACE VALUE") or row.get("FACE VALUE") or "").strip()
                        try:
                            fv = float(fv_raw) if fv_raw else None
                        except ValueError:
                            fv = None
                        parsed.append(
                            {
                                "symbol": f"{sym}.NS",
                                "base_symbol": sym,
                                "company_name": name,
                                "exchange": "NSE",
                                "series": (row.get(" SERIES") or row.get("SERIES") or "EQ").strip(),
                                "listing_date": (row.get(" DATE OF LISTING") or row.get("DATE OF LISTING") or "").strip() or None,
                                "isin": (row.get(" ISIN NUMBER") or row.get("ISIN NUMBER") or "").strip() or None,
                                "face_value": fv,
                            }
                        )
                    if parsed:
                        companies = parsed
                        _NSE_MASTER_CACHE["fetched_at"] = now
                        _NSE_MASTER_CACHE["companies"] = parsed
        except Exception as exc:
            fetch_error = str(exc)

    if companies:
        return {
            "companies": companies,
            "total": len(companies),
            "source_url": NSE_EQUITY_MASTER_URL,
            "publication_date": now_iso[:10],
            "data_date": now_iso[:10],
            "retrieval_timestamp": now_iso,
            "verification_status": "VERIFIED_NSE_OFFICIAL_MASTER",
        }
    return {
        "companies": [],
        "total": 0,
        "source_url": NSE_EQUITY_MASTER_URL,
        "retrieval_timestamp": now_iso,
        "verification_status": "DATA_UNAVAILABLE",
        "error": f"DATA UNAVAILABLE: NSE Equity Master unreachable ({fetch_error}).",
    }


def _infer_mf_plan_and_option(scheme_name: str, plan_col: str = "", option_col: str = "") -> tuple[str, str]:
    text = f"{scheme_name} {plan_col} {option_col}".lower()
    if "direct" in text:
        plan = "Direct"
    elif "regular" in text:
        plan = "Regular"
    else:
        plan = "UNKNOWN"

    if "idcw" in text or "dividend" in text:
        option = "IDCW"
    elif "growth" in text:
        option = "Growth"
    else:
        option = "UNKNOWN"
    return plan, option


async def search_amfi_mutual_funds(query: str = "", allow_demo_fallback: bool = True, limit: int = 15) -> dict[str, Any]:
    """Fetch and parse official AMFI NAVAll.txt feed with redirects followed."""
    now = datetime.now(timezone.utc)
    now_iso = now.isoformat()
    q = query.strip().lower()

    cached_at = _AMFI_CACHE.get("fetched_at")
    schemes: list[dict[str, Any]] = _AMFI_CACHE.get("schemes", [])
    fetch_error: Optional[str] = None

    if not schemes or not cached_at or (now - cached_at).total_seconds() > 14400:
        try:
            async with httpx.AsyncClient(timeout=12.0, follow_redirects=True, headers=BROWSER_HEADERS) as client:
                resp = await client.get(AMFI_NAV_URL)
                if resp.status_code == 200 and len(resp.text) > 1000:
                    parsed: list[dict[str, Any]] = []
                    current_category = "AMFI Registered Mutual Fund"
                    current_amc = None
                    for line in resp.text.splitlines():
                        line_s = line.strip()
                        if not line_s:
                            continue
                        if ";" not in line_s:
                            if "Schemes(" in line_s or "Scheme" in line_s:
                                current_category = line_s
                            elif "Mutual Fund" in line_s:
                                current_amc = line_s
                            continue
                        parts = line_s.split(";")
                        # Support both 6-column and 8-column AMFI NAVAll formats
                        if len(parts) >= 6 and parts[0].strip().isdigit():
                            if len(parts) >= 8:
                                s_code = parts[0].strip()
                                isin_g = parts[1].strip() or None
                                isin_r = parts[2].strip() or None
                                s_name = parts[3].strip()
                                plan_col = parts[4].strip()
                                opt_col = parts[5].strip()
                                nav_str = parts[6].strip()
                                nav_date = parts[7].strip()
                            else:
                                s_code = parts[0].strip()
                                isin_g = parts[1].strip() or None
                                isin_r = parts[2].strip() or None
                                s_name = parts[3].strip()
                                plan_col, opt_col = "", ""
                                nav_str = parts[4].strip()
                                nav_date = parts[5].strip()
                            try:
                                nav_val = float(nav_str)
                            except ValueError:
                                continue
                            plan, option = _infer_mf_plan_and_option(s_name, plan_col, opt_col)
                            parsed.append(
                                {
                                    "scheme_code": s_code,
                                    "scheme_name": s_name,
                                    "amc": current_amc,
                                    "plan_type": plan,
                                    "option_type": option,
                                    "isin_growth": isin_g,
                                    "isin_reinvest": isin_r,
                                    "nav_inr": round(nav_val, 4),
                                    "nav_date": nav_date,
                                    "category": current_category,
                                }
                            )
                    if parsed:
                        schemes = parsed
                        _AMFI_CACHE["fetched_at"] = now
                        _AMFI_CACHE["schemes"] = parsed
        except Exception as exc:
            fetch_error = str(exc)

    if schemes:
        matched = [s for s in schemes if not q or q in s["scheme_name"].lower() or q == s["scheme_code"]]
        latest_date = matched[0]["nav_date"] if matched else schemes[0]["nav_date"]
        return {
            "items": matched[:limit],
            "total_matched": len(matched),
            "source": "AMFI Official Daily NAV Registry (amfiindia.com)",
            "source_url": AMFI_NAV_URL,
            "publication_date": latest_date,
            "data_date": latest_date,
            "retrieval_timestamp": now_iso,
            "timestamp": now_iso,
            "update_status": "LIVE",
            "reliability_status": "OFFICIAL_REGISTRAR_FEED",
            "verification_status": "VERIFIED_AMFI_DATA",
            "is_live": True,
        }

    if allow_demo_fallback:
        matched_demo = [
            f for f in DEMO_EDUCATIONAL_FUNDS if not q or q in f["scheme_name"].lower() or q == f["scheme_code"]
        ]
        return {
            "items": matched_demo[:limit],
            "total_matched": len(matched_demo),
            "source": "MY WEALTH AI Offline Educational MF Reference (NOT LIVE AMFI NAV)",
            "source_url": "internal://demo-educational-reference",
            "publication_date": "STATIC",
            "data_date": "STATIC",
            "retrieval_timestamp": now_iso,
            "timestamp": now_iso,
            "update_status": "DEMO_EDUCATIONAL",
            "reliability_status": "STATIC_EDUCATIONAL_REFERENCE",
            "verification_status": "NON_LIVE_DEMO",
            "is_live": False,
            "notice": f"Live AMFI feed unreachable ({fetch_error or 'network disabled'}). Displaying clearly labeled educational reference funds.",
        }

    return {
        "items": [],
        "total_matched": 0,
        "source": "AMFI Official Daily NAV Registry",
        "source_url": AMFI_NAV_URL,
        "publication_date": None,
        "data_date": None,
        "retrieval_timestamp": now_iso,
        "timestamp": now_iso,
        "update_status": "UNAVAILABLE",
        "reliability_status": "OFFLINE_OR_UNREACHABLE",
        "verification_status": "DATA_UNAVAILABLE",
        "is_live": False,
        "error": f"DATA UNAVAILABLE: AMFI feed unreachable ({fetch_error}).",
    }


async def fetch_mfapi_scheme_history(scheme_code: str) -> dict[str, Any]:
    """Fetch complete historical AMFI NAV series + metadata from api.mfapi.in."""
    code = scheme_code.strip()
    url = MFAPI_SCHEME_URL.format(scheme_code=code)
    now_iso = _now_iso()
    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True, headers=BROWSER_HEADERS) as client:
            resp = await client.get(url)
            if resp.status_code == 200:
                payload = resp.json()
                meta = payload.get("meta") or {}
                nav_rows = payload.get("data") or []
                if meta and nav_rows:
                    return {
                        "scheme_code": str(meta.get("scheme_code") or code),
                        "scheme_name": meta.get("scheme_name", ""),
                        "amc": meta.get("fund_house"),
                        "scheme_type": meta.get("scheme_type"),
                        "category": meta.get("scheme_category"),
                        "isin_growth": meta.get("isin_growth"),
                        "isin_reinvest": meta.get("isin_div_reinvestment"),
                        "nav_history": nav_rows,  # [{date: "DD-MM-YYYY", nav: "..."}] newest first
                        "source_url": url,
                        "data_date": nav_rows[0].get("date") if nav_rows else None,
                        "retrieval_timestamp": now_iso,
                        "verification_status": "VERIFIED_AMFI_HISTORICAL_API",
                    }
    except Exception as exc:
        err = str(exc)
    else:
        err = "Scheme code not found."

    return {
        "scheme_code": code,
        "verification_status": "DATA_UNAVAILABLE",
        "source_url": url,
        "retrieval_timestamp": now_iso,
        "error": f"DATA UNAVAILABLE: Could not retrieve historical NAV series ({err}).",
    }


def get_macro_intelligence() -> dict[str, Any]:
    """Return official Indian macro reference indicators & official RBI/SEBI/AMFI portals."""
    now_iso = _now_iso()
    return {
        "indicators": DEMO_MACRO_INDICATORS,
        "official_portals": [
            {"name": "RBI (Reserve Bank of India)", "url": "https://www.rbi.org.in"},
            {"name": "SEBI Investor Portal", "url": "https://investor.sebi.gov.in"},
            {"name": "NSE India", "url": "https://www.nseindia.com"},
            {"name": "BSE India", "url": "https://www.bseindia.com"},
            {"name": "AMFI India", "url": "https://www.amfiindia.com"},
        ],
        "source": "Official Portal Directory + Reference Macro Benchmarks",
        "source_url": "https://www.rbi.org.in",
        "publication_date": "STATIC_REFERENCE",
        "data_date": "STATIC_REFERENCE",
        "retrieval_timestamp": now_iso,
        "timestamp": now_iso,
        "update_status": "REFERENCE_BENCHMARK",
        "reliability_status": "EDUCATIONAL_REFERENCE",
        "verification_status": "CLEARLY_LABELED_REFERENCE",
    }
