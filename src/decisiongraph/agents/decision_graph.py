import logging
from langgraph.graph import StateGraph, START, END
from langgraph.constants import Send
from langgraph.checkpoint.memory import MemorySaver
from decisiongraph.agents.decision_graph_state import DecisionGraphState
from decisiongraph.agents.nodes.finalize_node import finalize_node
from decisiongraph.agents.nodes.human_review_node import human_review_node
from decisiongraph.agents.nodes.market_agent_node import market_agent_node
from decisiongraph.agents.nodes.rnd_agent_node import rnd_agent_node
from decisiongraph.agents.nodes.supervisor_agent_node import supervisor_agent_node
from decisiongraph.agents.nodes.financial_agent_node import financial_agent_node
from decisiongraph.agents.nodes.internal_strategy_agent_node import internal_strategy_agent_node
from decisiongraph.agents.nodes.synthesizer_agent_node import synthesizer_agent_node
from decisiongraph.config import MAX_REVISIONS

logger = logging.getLogger(__name__)

def route_to_agents(state: DecisionGraphState):
    agents_needed = {sq["agent"] for sq in state["sub_questions"]}
    logger.info("[Graph] routing from supervisor to agents: %s", sorted(agents_needed))
    return [Send(agent, state) for agent in agents_needed]

def route_after_human(state: DecisionGraphState) -> str:
    decision = state.get("human_decision")
    revision_count = state.get("revision_count", 0)

    if decision == "needs_revision" and revision_count < MAX_REVISIONS:
        logger.info(
            "[Graph] human requested revision (%d/%d) — routing back to supervisor",
            revision_count,
            MAX_REVISIONS,
        )
        return "retry"
    logger.info(
        "[Graph] human review complete (decision=%s, revision_count=%d) — routing to finalize",
        decision,
        revision_count,
    )
    return "finalize"

def build_graph(checkpointer=None):
    graph = StateGraph(DecisionGraphState)

    graph.add_node("supervisor", supervisor_agent_node)
    graph.add_node("internal_strategy", internal_strategy_agent_node)
    graph.add_node("financial", financial_agent_node)
    graph.add_node("market", market_agent_node)
    graph.add_node("rnd", rnd_agent_node)
    graph.add_node("synthesizer", synthesizer_agent_node)
    graph.add_node("human_review", human_review_node)
    graph.add_node("finalize", finalize_node)

    graph.add_edge(START, "supervisor")

    graph.add_conditional_edges("supervisor", route_to_agents, ["market", "financial", "rnd", "internal_strategy"])

    graph.add_edge("market", "synthesizer")
    graph.add_edge("financial", "synthesizer")
    graph.add_edge("rnd", "synthesizer")
    graph.add_edge("internal_strategy", "synthesizer")

    graph.add_edge("synthesizer", "human_review")

    graph.add_conditional_edges(
        "human_review",
        route_after_human,
        {"retry": "supervisor", "finalize": "finalize"},
    )

    graph.add_edge("finalize", END)

    return graph.compile(
        checkpointer=checkpointer or MemorySaver(),
        interrupt_before=["human_review"],
    )

