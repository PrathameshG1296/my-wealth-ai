"""AI Orchestrator coordinating the 10 Specialist Agents via LangGraph (with optional local/free LLM phrasing)."""

from __future__ import annotations

from typing import Any, TypedDict

import httpx

from app.agents.schemas import AgentInput, AgentOutput
from app.agents.specialist_agents import agent_10_second_opinion, SPECIALIST_PIPELINE
from app.config import settings

try:
    from langgraph.graph import END, StateGraph
    HAS_LANGGRAPH = True
except Exception:
    HAS_LANGGRAPH = False


class OrchestratorState(TypedDict):
    agent_input: AgentInput
    outputs: list[AgentOutput]
    llm_note: str


def _run_specialists_node(state: OrchestratorState) -> dict[str, Any]:
    inp = state["agent_input"]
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
    return {"outputs": outputs}


def _run_second_opinion_node(state: OrchestratorState) -> dict[str, Any]:
    inp = state["agent_input"]
    prior = state["outputs"]
    tenth = agent_10_second_opinion(inp, prior)
    return {"outputs": [*prior, tenth]}


async def _optional_local_llm_explanation(inp: AgentInput, outputs: list[AgentOutput]) -> str:
    """Optionally enrich beginner explanation via local Ollama if owner configured OLLAMA_BASE_URL."""
    if not settings.OLLAMA_BASE_URL:
        return ""
    lang_name = {"hi": "Hindi", "mr": "Marathi", "en": "English"}.get(inp.language, "Hindi")
    facts = "\n".join(f"- {a.agent_name} ({a.stance}): {a.summary}" for a in outputs[:5])
    prompt = (
        f"You are MY WEALTH AI explaining finances to a complete beginner in simple {lang_name}. "
        f"Do NOT invent any numbers, do NOT promise guaranteed returns. "
        f"Question: {inp.query}\nVerified Agent Facts:\n{facts}\nGive a 3-sentence simple explanation:"
    )
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.post(
                f"{settings.OLLAMA_BASE_URL.rstrip('/')}/api/generate",
                json={"model": settings.OLLAMA_MODEL, "prompt": prompt, "stream": False},
            )
            if resp.status_code == 200:
                return str(resp.json().get("response", "")).strip()
    except Exception:
        return ""
    return ""


async def orchestrate_agents(inp: AgentInput) -> tuple[list[AgentOutput], str]:
    """Run the modular 10-agent graph and optional local LLM helper."""
    if HAS_LANGGRAPH:
        graph = StateGraph(OrchestratorState)
        graph.add_node("specialists", _run_specialists_node)
        graph.add_node("second_opinion", _run_second_opinion_node)
        graph.set_entry_point("specialists")
        graph.add_edge("specialists", "second_opinion")
        graph.add_edge("second_opinion", END)
        compiled = graph.compile()
        result = compiled.invoke({"agent_input": inp, "outputs": [], "llm_note": ""})
        outputs = result["outputs"]
    else:
        state = _run_specialists_node({"agent_input": inp, "outputs": [], "llm_note": ""})
        final = _run_second_opinion_node({"agent_input": inp, "outputs": state["outputs"], "llm_note": ""})
        outputs = final["outputs"]

    llm_note = await _optional_local_llm_explanation(inp, outputs)
    return outputs, llm_note
