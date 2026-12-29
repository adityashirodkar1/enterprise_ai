from decisiongraph.agents.decision_graph_state import DecisionGraphState


def finalize_node(state: DecisionGraphState) -> dict:
    decision = state.get("human_decision", "approved")
    draft = state.get("final_report") or ""
    return {"final_report": f"{draft}\n\n---\nApproval status: {decision}"}