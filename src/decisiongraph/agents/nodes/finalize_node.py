from decisiongraph.agents.decision_graph_state import DecisionGraphState


def finalize_node(state: DecisionGraphState) -> dict:
    decision = state["human_decision"]
    if decision not in {"approved", "rejected"}:
        raise ValueError("Finalization requires a terminal human decision.")
    return {"final_report": f"{state['final_report']}\n\n---\nHuman decision — **{decision}**"}
