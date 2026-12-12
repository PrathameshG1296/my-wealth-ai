"""Module 1-8 API Router: Company Discovery, Stock Selection, Mutual Fund Analysis, Opportunity Scanner & Beginner 10-Q Reports."""

from __future__ import annotations

import asyncio
import json
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.agents.orchestrator import orchestrate_agents
from app.agents.schemas import AgentInput, LanguageCode
from app.data.sources import get_macro_intelligence
from app.database import get_db
from app.decision.engine import evaluate_central_decision
from app.models import (
    DeviceSession,
    ListedCompanyRecord,
    OpportunityScanResult,
    OwnerAccount,
)
from app.research.beginner_report import build_ten_question_report, glossary_for_beginners
from app.research.mf_engine import compare_mutual_funds, research_and_persist_mutual_fund
from app.research.scanner import run_opportunity_scan
from app.research.stock_engine import research_and_persist_company, sync_nse_company_directory
from app.routers.intelligence import _load_owner_context
from app.security import get_unlocked_owner

router = APIRouter(prefix="/api/research", tags=["Real Investment Intelligence"])


class CompareFundsRequest(BaseModel):
    scheme_codes: list[str] = Field(min_length=2, max_length=5)


class FullDecisionRequest(BaseModel):
    asset_type: str = Field(pattern="^(stock|mutual_fund|sip)$")
    symbol_or_code: str = Field(min_length=1, max_length=40)
    proposed_amount_inr: Optional[float] = 5000.0
    horizon_years: Optional[int] = 7
    language: Optional[LanguageCode] = None
    query: str = ""


class ScannerRunRequest(BaseModel):
    seed_symbols: list[str] = Field(default_factory=list)
    seed_scheme_codes: list[str] = Field(default_factory=list)


@router.post("/companies/sync")
async def api_sync_nse_companies(
    force: bool = Query(default=False),
    _: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner),
    db: Session = Depends(get_db),
):
    return await sync_nse_company_directory(db, force_refresh=force)


@router.get("/companies/search")
async def api_search_companies(
    q: str = Query(default=""),
    limit: int = Query(default=25, ge=1, le=100),
    _: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner),
    db: Session = Depends(get_db),
):
    total = db.query(ListedCompanyRecord).count()
    sync_info = None
    if total == 0:
        sync_info = await sync_nse_company_directory(db, force_refresh=False)
        total = db.query(ListedCompanyRecord).count()

    query = db.query(ListedCompanyRecord)
    term = q.strip()
    if term:
        like = f"%{term}%"
        query = query.filter(
            or_(
                ListedCompanyRecord.symbol.ilike(like),
                ListedCompanyRecord.base_symbol.ilike(like),
                ListedCompanyRecord.company_name.ilike(like),
                ListedCompanyRecord.isin.ilike(like),
            )
        )
    rows = query.order_by(ListedCompanyRecord.base_symbol.asc()).limit(limit).all()
    return {
        "total_in_directory": total,
        "sync_info": sync_info,
        "items": [
            {
                "symbol": r.symbol,
                "base_symbol": r.base_symbol,
                "company_name": r.company_name,
                "exchange": r.exchange,
                "series": r.series,
                "isin": r.isin,
                "listing_date": r.listing_date,
                "face_value": r.face_value,
                "source_url": r.source_url,
            }
            for r in rows
        ],
    }


@router.get("/company/{symbol}")
async def api_research_company(
    symbol: str,
    lang: Optional[LanguageCode] = Query(default=None),
    ctx: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner),
    db: Session = Depends(get_db),
):
    owner, _ = ctx
    use_lang: LanguageCode = lang or owner.preferred_language  # type: ignore[assignment]
    profile_dict, _ = _load_owner_context(db, owner)

    analysis = await research_and_persist_company(db, symbol)
    beginner_report = build_ten_question_report(
        lang=use_lang,
        asset_type="stock",
        symbol_or_topic=symbol,
        company_analysis=analysis,
        mf_analysis={},
        final_decision="More research required" if analysis.get("verification_status") == "DATA_UNAVAILABLE" else analysis.get("classification", "More research required"),
        supporting_evidence=analysis.get("supporting_evidence") or [],
        opposing_evidence=analysis.get("opposing_evidence") or [],
        profile_data=profile_dict,
    )
    return {
        "company_analysis": analysis,
        "beginner_report": beginner_report,
    }


@router.get("/mutual-fund/{scheme_code}")
async def api_research_mutual_fund(
    scheme_code: str,
    lang: Optional[LanguageCode] = Query(default=None),
    ctx: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner),
    db: Session = Depends(get_db),
):
    owner, _ = ctx
    use_lang: LanguageCode = lang or owner.preferred_language  # type: ignore[assignment]
    profile_dict, _ = _load_owner_context(db, owner)

    mf = await research_and_persist_mutual_fund(db, scheme_code)
    beginner_report = build_ten_question_report(
        lang=use_lang,
        asset_type="mutual_fund",
        symbol_or_topic=scheme_code,
        company_analysis={},
        mf_analysis=mf,
        final_decision="More research required" if mf.get("verification_status") == "DATA_UNAVAILABLE" else "Suitable for further consideration",
        supporting_evidence=mf.get("supporting_evidence") or [],
        opposing_evidence=mf.get("opposing_evidence") or [],
        profile_data=profile_dict,
    )
    return {
        "mutual_fund_analysis": mf,
        "beginner_report": beginner_report,
    }


@router.post("/mutual-funds/compare")
async def api_compare_mutual_funds(
    req: CompareFundsRequest,
    _: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner),
    db: Session = Depends(get_db),
):
    results = await asyncio.gather(*(research_and_persist_mutual_fund(db, c) for c in req.scheme_codes))
    return compare_mutual_funds(list(results))


@router.post("/scanner/run")
async def api_run_opportunity_scanner(
    req: ScannerRunRequest,
    ctx: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner),
    db: Session = Depends(get_db),
):
    owner, _ = ctx
    if req.seed_symbols:
        await asyncio.gather(*(research_and_persist_company(db, s) for s in req.seed_symbols[:6]))
    if req.seed_scheme_codes:
        await asyncio.gather(*(research_and_persist_mutual_fund(db, c) for c in req.seed_scheme_codes[:5]))
    return run_opportunity_scan(db, owner.id)


@router.get("/scanner/latest")
def api_latest_opportunity_scan(
    ctx: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner),
    db: Session = Depends(get_db),
):
    owner, _ = ctx
    latest = db.query(OpportunityScanResult).order_by(OpportunityScanResult.created_at.desc()).first()
    if latest:
        try:
            return json.loads(latest.summary_json)
        except Exception:
            pass
    return run_opportunity_scan(db, owner.id)


@router.post("/decide")
async def api_full_investment_decision(
    req: FullDecisionRequest,
    ctx: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner),
    db: Session = Depends(get_db),
):
    """Run real research (Modules 1-3) + 10 Specialist Agents (Module 6) + 9-Gate Decision Engine (Module 7) + 10-Q Beginner Report (Module 8)."""
    owner, _ = ctx
    lang: LanguageCode = req.language or owner.preferred_language  # type: ignore[assignment]
    profile_dict, holdings_list = _load_owner_context(db, owner)

    company_analysis: dict = {}
    mf_analysis: dict = {}
    market_data: dict = {"update_status": "REFERENCE_BENCHMARK", "timestamp": datetime.now(timezone.utc).isoformat()}

    if req.asset_type == "stock":
        company_analysis = await research_and_persist_company(db, req.symbol_or_code)
        market_data = {
            "symbol": company_analysis.get("symbol"),
            "name": company_analysis.get("company_name"),
            "price_inr": company_analysis.get("current_price_inr"),
            "update_status": "UNAVAILABLE" if company_analysis.get("verification_status") == "DATA_UNAVAILABLE" else "LIVE",
            "retrieval_timestamp": (company_analysis.get("provenance") or {}).get("retrieval_timestamp"),
        }
    elif req.asset_type == "mutual_fund":
        mf_analysis = await research_and_persist_mutual_fund(db, req.symbol_or_code)
        market_data = {
            "symbol": mf_analysis.get("scheme_code"),
            "name": mf_analysis.get("scheme_name"),
            "price_inr": mf_analysis.get("nav_inr"),
            "update_status": "UNAVAILABLE" if mf_analysis.get("verification_status") == "DATA_UNAVAILABLE" else "LIVE",
            "retrieval_timestamp": (mf_analysis.get("provenance") or {}).get("retrieval_timestamp"),
        }

    inp = AgentInput(
        query=req.query or f"Full research decision for {req.symbol_or_code}",
        symbol_or_topic=req.symbol_or_code,
        asset_type=req.asset_type,
        proposed_amount_inr=req.proposed_amount_inr,
        horizon_years=req.horizon_years,
        language=lang,
        profile_data=profile_dict,
        portfolio_holdings=holdings_list,
        market_data=market_data,
        company_analysis=company_analysis,
        mf_analysis=mf_analysis,
        macro_data=get_macro_intelligence(),
        scam_check_text=req.query,
    )
    agent_reports, llm_note = await orchestrate_agents(inp)
    decision = evaluate_central_decision(inp, agent_reports)

    return {
        "decision": decision.model_dump(),
        "company_analysis": company_analysis or None,
        "mutual_fund_analysis": mf_analysis or None,
        "llm_enrichment": llm_note,
    }


@router.get("/glossary")
def api_beginner_glossary(
    lang: LanguageCode = Query(default="hi"),
):
    return {"language": lang, "terms": glossary_for_beginners(lang)}
