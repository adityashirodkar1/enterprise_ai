import logging

from decisiongraph.agents.decision_graph_state import DecisionGraphState
from decisiongraph.agents.llm_output_schema import SupervisorPlan
from decisiongraph.config import MAX_REVISIONS, SUPERVISOR_AGENT_MODEL
from decisiongraph.local_model import LocalModelError, structured
from decisiongraph.prompts.system.supervisor_system_prompt import SUPERVISOR_SYSTEM_PROMPT

logger = logging.getLogger(__name__)

DOMAINS = {
    "market": "market demand, competitors, and go-to-market conditions",
    "financial": "costs, pricing, revenues, investment, and material financial risks",
    "rnd": "technical readiness, engineering dependencies, and implementation risks",
    "internal_strategy": "internal evidence, organizational readiness, and strategic alignment",
}


def supervisor_agent_node(state: DecisionGraphState):
    feedback = state.get("review_feedback", "")
    revision = state.get("human_decision") == "needs_revision"
    count = state.get("revision_count", 0) + int(revision)
    query = state["query"]
    phase = (
        f"Revision {count} of {MAX_REVISIONS}. Target this feedback: {feedback}"
        if revision else
        "Initial investigation. Use only the specialists necessary to answer the question. "
        "Use all four for a broad launch or market-entry recommendation."
    )
    try:
        plan = structured(
            SUPERVISOR_AGENT_MODEL, SupervisorPlan, SUPERVISOR_SYSTEM_PROMPT,
            f"Business question\n{query}\n\nExecution phase\n{phase}\n\n"
            "For an initial question outside Technology / SaaS market intelligence, set in_scope to false "
            "and return an empty sub_questions list. For a revision, preserve the scope of the original question.",
            max_tokens=570,
        )
        if not revision and not plan.in_scope:
            return {"sub_questions": [], "final_report": "DecisionGraph handles Technology / SaaS market intelligence questions."}
        assignments = {item.agent: item.text.strip() for item in plan.sub_questions if item.text.strip()}
    except LocalModelError as exc:
        logger.warning("Supervisor planning failed; using domain tasks: %s", exc)
        assignments = {}
    if not assignments:
        for agent, domain in DOMAINS.items():
            task = f"For the question '{query}', investigate {domain}."
            if revision:
                task += f" Address this review feedback where relevant: {feedback}"
            assignments[agent] = task
    return {
        "sub_questions": [{"agent": agent, "text": task} for agent, task in assignments.items()],
        "revision_count": count,
        "human_decision": None,
        "review_feedback": "",
    }
