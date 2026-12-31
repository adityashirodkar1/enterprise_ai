from typing import TypedDict

from decisiongraph.agents.evidence import Evidence


class SubQuestion(TypedDict):
    text: str
    agent: str


class DecisionGraphState(TypedDict, total=False):
    query: str
    sub_questions: list[SubQuestion]
    market_findings: dict
    financial_findings: dict
    rnd_findings: dict
    internal_strategy_findings: dict
    market_evidence: list[Evidence]
    financial_evidence: list[Evidence]
    rnd_evidence: list[Evidence]
    internal_strategy_evidence: list[Evidence]
    evidence: dict[str, Evidence]
    relationships: list[dict]
    draft: dict
    verification: dict
    final_report: str
    revision_count: int
    human_decision: str | None
    review_feedback: str
    review_history: list[dict]
