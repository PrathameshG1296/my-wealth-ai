"""API Router for the Category-First Investment Research System (22 Categories + Multi Cap + Look-Through Importer)."""

from __future__ import annotations

import csv
import io
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.agents.schemas import LanguageCode
from app.database import get_db
from app.models import DeviceSession, MutualFundPortfolioHolding, OwnerAccount
from app.research.category_engine import CATEGORY_MAP, list_all_categories, research_category
from app.security import get_unlocked_owner

router = APIRouter(prefix="/api/categories", tags=["Category Research System"])


class CategoryResearchRequest(BaseModel):
    monthly_amount_inr: float = Field(default=5000.0, ge=0)
    lump_sum_inr: float = Field(default=50000.0, ge=0)
    horizon_years: int = Field(default=7, ge=1, le=50)
    language: Optional[LanguageCode] = None


class HoldingRowInput(BaseModel):
    company_name: str = Field(min_length=1, max_length=220)
    symbol: Optional[str] = None
    isin: Optional[str] = None
    market_cap_bucket: str = Field(default="Large Cap", pattern="^(Large Cap|Mid Cap|Small Cap|Debt|Cash|Other)$")
    sector: str = "General"
    allocation_pct: float = Field(gt=0, le=100)


class HoldingsImportRequest(BaseModel):
    source_url: str = Field(min_length=5, max_length=300)
    disclosure_date: str = Field(min_length=4, max_length=24)
    holdings: list[HoldingRowInput] = Field(default_factory=list)
    csv_text: Optional[str] = None


@router.get("")
def api_list_categories(
    lang: LanguageCode = Query(default="hi"),
    _: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner),
):
    return {"language": lang, "categories": list_all_categories(lang)}


@router.post("/{category_id}/research")
async def api_research_category(
    category_id: str,
    req: CategoryResearchRequest,
    ctx: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner),
    db: Session = Depends(get_db),
):
    if category_id not in CATEGORY_MAP:
        raise HTTPException(status_code=404, detail=f"Category '{category_id}' not found.")
    owner, _ = ctx
    lang: LanguageCode = req.language or owner.preferred_language  # type: ignore[assignment]
    return await research_category(
        db=db,
        owner_id=owner.id,
        category_id=category_id,
        monthly_amount_inr=req.monthly_amount_inr,
        lump_sum_inr=req.lump_sum_inr,
        horizon_years=req.horizon_years,
        lang=lang,
    )


@router.post("/mutual-funds/{scheme_code}/holdings-import")
def api_import_mf_holdings(
    scheme_code: str,
    req: HoldingsImportRequest,
    _: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner),
    db: Session = Depends(get_db),
):
    """Import verified AMC monthly portfolio disclosure rows (JSON or CSV) for look-through & overlap checks."""
    rows_to_insert: list[HoldingRowInput] = list(req.holdings)

    if req.csv_text and req.csv_text.strip():
        reader = csv.DictReader(io.StringIO(req.csv_text.strip()))
        for r in reader:
            cname = (r.get("company_name") or r.get("Company") or r.get("Name") or "").strip()
            pct_str = (r.get("allocation_pct") or r.get("Allocation") or r.get("Weight") or "").strip().replace("%", "")
            if not cname or not pct_str:
                continue
            try:
                pct_val = float(pct_str)
            except ValueError:
                continue
            bucket = (r.get("market_cap_bucket") or r.get("Bucket") or "Large Cap").strip()
            if bucket not in {"Large Cap", "Mid Cap", "Small Cap", "Debt", "Cash", "Other"}:
                bucket = "Other"
            rows_to_insert.append(
                HoldingRowInput(
                    company_name=cname,
                    symbol=(r.get("symbol") or r.get("Symbol") or "").strip() or None,
                    isin=(r.get("isin") or r.get("ISIN") or "").strip() or None,
                    market_cap_bucket=bucket,
                    sector=(r.get("sector") or r.get("Sector") or "General").strip(),
                    allocation_pct=pct_val,
                )
            )

    if not rows_to_insert:
        raise HTTPException(status_code=400, detail="No valid portfolio holding rows provided.")

    # Replace previous disclosure snapshot for this scheme_code
    db.query(MutualFundPortfolioHolding).filter(MutualFundPortfolioHolding.scheme_code == scheme_code).delete()
    now = datetime.now(timezone.utc)
    for row in rows_to_insert:
        db.add(
            MutualFundPortfolioHolding(
                scheme_code=scheme_code,
                company_name=row.company_name,
                symbol=row.symbol,
                isin=row.isin,
                market_cap_bucket=row.market_cap_bucket,
                sector=row.sector,
                allocation_pct=row.allocation_pct,
                source_url=req.source_url,
                disclosure_date=req.disclosure_date,
                retrieved_at=now,
            )
        )
    db.commit()
    return {
        "imported_count": len(rows_to_insert),
        "scheme_code": scheme_code,
        "disclosure_date": req.disclosure_date,
        "source_url": req.source_url,
    }
