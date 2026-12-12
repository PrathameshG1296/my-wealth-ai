"""Strict Pydantic schemas for the 10 Specialist AI Agents and Central Decision Engine."""

from __future__ import annotations

from typing import Any, Literal, Optional
from pydantic import BaseModel, Field


LanguageCode = Literal["hi", "mr", "en"]
AgentStance = Literal["FAVORABLE", "CAUTIOUS", "NEGATIVE", "INSUFFICIENT_DATA"]
DecisionVerdict = Literal[
    "INVESTIGATE",
    "CONSIDER",
    "WAIT",
    "HOLD / MONITOR",
    "AVOID",
    "INSUFFICIENT DATA",
]
FinalDecisionLabel = Literal[
    "Suitable for further consideration",
    "Wait and monitor",
    "More research required",
    "Not suitable for this investor",
    "Avoid due to serious risk",
]


class EvidenceRef(BaseModel):
    source: str
    metric: str
    value: str
    timestamp: str
    status: str  # LIVE | DEMO_EDUCATIONAL | ACTUAL_RECORDED | DETERMINISTIC_CALC | UNAVAILABLE


class AgentInput(BaseModel):
    query: str = ""
    symbol_or_topic: str = ""
    asset_type: str = "general"  # stock | mutual_fund | sip | gold | fd | general
    proposed_amount_inr: Optional[float] = None
    horizon_years: Optional[int] = None
    language: LanguageCode = "hi"
    profile_data: dict[str, Any] = Field(default_factory=dict)
    portfolio_holdings: list[dict[str, Any]] = Field(default_factory=list)
    market_data: dict[str, Any] = Field(default_factory=dict)
    company_analysis: dict[str, Any] = Field(default_factory=dict)
    mf_analysis: dict[str, Any] = Field(default_factory=dict)
    macro_data: dict[str, Any] = Field(default_factory=dict)
    scam_check_text: str = ""


class AgentOutput(BaseModel):
    agent_id: str
    agent_number: int
    agent_name: str
    role: str
    stance: AgentStance
    confidence: float = Field(ge=0.0, le=1.0)
    summary: str
    detailed_explanation: str
    evidence: list[EvidenceRef] = Field(default_factory=list)
    data_freshness: str
    limitations: list[str] = Field(default_factory=list)
    critical_safety_flag: bool = False
    safety_reason: Optional[str] = None
    error: Optional[str] = None


class DecisionGateResult(BaseModel):
    gate_number: int
    gate_name: str
    passed: bool
    is_critical_safety: bool = False
    status: str  # PASS | WARN | FAIL
    reason: str


class CentralDecisionReport(BaseModel):
    verdict: DecisionVerdict
    final_decision_label: FinalDecisionLabel
    safety_veto_triggered: bool
    veto_reasons: list[str] = Field(default_factory=list)
    supporting_evidence: list[str] = Field(default_factory=list)
    opposing_evidence: list[str] = Field(default_factory=list)
    gates: list[DecisionGateResult]
    agent_reports: list[AgentOutput]
    plain_language_summary: str
    beginner_action_steps: list[str]
    beginner_ten_qa_report: dict[str, Any] = Field(default_factory=dict)
    disclaimer: str
    generated_at: str
