import json
import logging
from typing import Literal

from pydantic import BaseModel, Field

from decisiongraph.agents.decision_graph_state import DecisionGraphState
from decisiongraph.agents.evidence import workbook_research
from decisiongraph.config import SYNTHESISOR_AGENT_MODEL
from decisiongraph.local_model import LocalModelError, structured
from decisiongraph.prompts.system.synthesizer_agent_system_prompt import SYNTHESIZER_SYSTEM_PROMPT

logger = logging.getLogger(__name__)


class Claim(BaseModel):
    topic: str
    text: str
    citations: list[str] = Field(min_length=1, max_length=4)


class Draft(BaseModel):
    decision: Literal["go", "no_go", "defer"]
    rationale: str
    citations: list[str] = Field(max_length=5)
    claims: list[Claim] = Field(max_length=5)
    gaps: list[str] = Field(max_length=6)
    conflicts: list[str] = Field(max_length=4)


def synthesizer_agent_node(state: DecisionGraphState) -> dict:
    internal = state.get("internal_strategy_evidence", [])
    local, relationships = [], []
    logger.info("[Synthesis] Looking up relevant workbook records and relationships")
    try:
        local, relationships = workbook_research(state["query"], internal)
    except (OSError, ValueError) as exc:
        logger.warning("Workbook lookup failed: %s", exc)

    source_groups = [
        ("D", internal[:7]),
        ("B", local[:12]),
        ("M", state.get("market_evidence", [])[:6]),
        ("F", state.get("financial_evidence", [])[:4]),
        ("R", state.get("rnd_evidence", [])[:6]),
    ]
    evidence = {
        f"{prefix}{number}": source
        for prefix, sources in source_groups
        for number, source in enumerate(sources, 1)
    }
    logger.info("[Synthesis] Collected %d source excerpts and %d workbook relationships",
                len(evidence), len(relationships))
    summaries = {
        key: {"findings": item["findings"][:800], "data_gaps": item["data_gaps"][:450]}
        for key, item in state.items() if key.endswith("_findings")
    }
    history = state.get("review_history", [])
    feedback = history[-1]["feedback"] if history and history[-1]["decision"] == "needs_revision" else ""
    try:
        draft = structured(
            SYNTHESISOR_AGENT_MODEL, Draft, SYNTHESIZER_SYSTEM_PROMPT,
            f"Business question\n{state['query']}\n\nReviewer feedback\n{feedback or 'Initial draft'}"
            f"\n\nSpecialist notes\n{json.dumps(summaries, ensure_ascii=False)}"
            f"\n\nSource excerpts\n{json.dumps(evidence, ensure_ascii=False)}",
            max_tokens=1050,
        )
    except LocalModelError as exc:
        logger.warning("Synthesis failed: %s", exc)
        draft = Draft(
            decision="defer", rationale="A structured decision could not be generated.",
            citations=[], claims=[], gaps=["Synthesis did not produce a usable draft."], conflicts=[],
        )
    logger.info("[Synthesis] Draft recommendation %s with %d candidate claims", draft.decision, len(draft.claims))
    return {"draft": draft.model_dump(), "evidence": evidence, "relationships": relationships}
