from decisiongraph.agents.decision_graph_state import DecisionGraphState


def human_review_node(state: DecisionGraphState):
    decision = state.get("human_decision")
    if decision is None:
        raise ValueError(
            "human_review executed without a human_decision in state — "
            "was update_state() called before resuming?"
        )
    print(f"[human_review] decision={decision}, revision_count={state.get('revision_count')}")
    return {}