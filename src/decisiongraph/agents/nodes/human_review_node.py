from langgraph.types import interrupt

from decisiongraph.agents.decision_graph_state import DecisionGraphState
from decisiongraph.config import MAX_REVISIONS


def human_review_node(state: DecisionGraphState) -> dict:
    revision_count = state.get("revision_count", 0)
    choices = ["approved", "rejected"]
    if revision_count < MAX_REVISIONS:
        choices.append("needs_revision")

    request = {
        "report": state["final_report"],
        "choices": choices,
        "revision_count": revision_count,
        "max_revisions": MAX_REVISIONS,
    }
    while True:
        response = interrupt(request)
        if not isinstance(response, dict) or response.get("decision") not in choices:
            request = {**request, "error": "Choose an available review decision."}
            continue
        decision = response["decision"]
        feedback = response.get("feedback", "")
        feedback = feedback.strip() if isinstance(feedback, str) else ""
        if decision == "needs_revision" and not feedback:
            request = {**request, "error": "Revision requests need feedback."}
            continue
        return {
            "human_decision": decision,
            "review_feedback": feedback,
            "review_history": [
                *state.get("review_history", []),
                {"decision": decision, "feedback": feedback, "revision_count": revision_count},
            ],
        }
