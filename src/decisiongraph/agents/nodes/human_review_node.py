import logging

from decisiongraph.agents.decision_graph_state import DecisionGraphState

logger = logging.getLogger(__name__)


def human_review_node(state: DecisionGraphState):
    decision = state.get("human_decision")
    revision_count = state.get("revision_count")
    logger.info("[Human Review] starting (decision=%s, revision_count=%s)", decision, revision_count)
    if decision is None:
        logger.error("[Human Review] missing human_decision in state")
        raise ValueError(
            "human_review executed without a human_decision in state — "
            "was update_state() called before resuming?"
        )
    logger.info("[Human Review] completed — decision=%s, revision_count=%s", decision, revision_count)
    return {}