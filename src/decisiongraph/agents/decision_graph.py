import logging
from functools import wraps
from time import monotonic

from langgraph.checkpoint.memory import MemorySaver
from langgraph.config import get_stream_writer
from langgraph.errors import GraphInterrupt
from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

from decisiongraph.agents.decision_graph_state import DecisionGraphState
from decisiongraph.agents.nodes.finalize_node import finalize_node
from decisiongraph.agents.nodes.financial_agent_node import financial_agent_node
from decisiongraph.agents.nodes.human_review_node import human_review_node
from decisiongraph.agents.nodes.internal_strategy_agent_node import internal_strategy_agent_node
from decisiongraph.agents.nodes.market_agent_node import market_agent_node
from decisiongraph.agents.nodes.rnd_agent_node import rnd_agent_node
from decisiongraph.agents.nodes.supervisor_agent_node import supervisor_agent_node
from decisiongraph.agents.nodes.synthesizer_agent_node import synthesizer_agent_node
from decisiongraph.agents.nodes.verify_node import verify_node
from decisiongraph.local_model import model_stage

logger = logging.getLogger(__name__)

SPECIALISTS = {
    "market": market_agent_node, "financial": financial_agent_node,
    "rnd": rnd_agent_node, "internal_strategy": internal_strategy_agent_node,
}

STAGE_NAMES = {
    "supervisor": "Supervisor",
    "market": "Market",
    "financial": "Financial",
    "rnd": "R&D",
    "internal_strategy": "Internal Strategy",
    "synthesizer": "Synthesis",
    "verify": "Evidence Verification",
    "human_review": "Human Review",
    "finalize": "Finalization",
}


def log_stage(name, node):
    stage = STAGE_NAMES[name]

    @wraps(node)
    def run(state):
        token = model_stage.set(stage)
        start = monotonic()
        writer = get_stream_writer()
        revision = state.get("revision_count", 0)
        writer({"type": "stage", "stage": name, "state": "running", "revision": revision})
        logger.info("[%s] Started (revision %d)", stage, state.get("revision_count", 0))
        try:
            result = node(state)
            writer({"type": "stage", "stage": name, "state": "completed",
                    "revision": result.get("revision_count", revision), "seconds": round(monotonic() - start, 1)})
            logger.info("[%s] Completed (%.1fs)", stage, monotonic() - start)
            return result
        except GraphInterrupt:
            writer({"type": "stage", "stage": name, "state": "waiting", "revision": revision})
            logger.info("[%s] Paused for a reviewer response", stage)
            raise
        except Exception as exc:
            writer({"type": "stage", "stage": name, "state": "failed", "revision": revision, "message": str(exc)})
            logger.exception("[%s] Failed (%.1fs)", stage, monotonic() - start)
            raise
        finally:
            model_stage.reset(token)

    return run


def route_to_agents(state: DecisionGraphState):
    agents = sorted({task["agent"] for task in state["sub_questions"]})
    if agents:
        logger.info("Dispatching specialist branches — %s", ", ".join(STAGE_NAMES[agent] for agent in agents))
    if not agents:
        logger.info("Supervisor found no in-scope work. Ending investigation.")
        return END
    return [
        Send(agent, {
            "query": state["query"], "sub_questions": state["sub_questions"],
            "revision_count": state.get("revision_count", 0),
        })
        for agent in agents
    ]


def route_after_human(state: DecisionGraphState) -> str:
    decision = state["human_decision"]
    step = "supervisor" if decision == "needs_revision" else "finalize"
    logger.info("[Human Review] Recorded %s. Next step — %s", decision, STAGE_NAMES[step])
    return step


def _workflow():
    graph = StateGraph(DecisionGraphState)
    nodes = {
        "supervisor": supervisor_agent_node, **SPECIALISTS,
        "synthesizer": synthesizer_agent_node, "verify": verify_node,
        "human_review": human_review_node, "finalize": finalize_node,
    }
    for name, node in nodes.items():
        graph.add_node(name, log_stage(name, node))
    for name in SPECIALISTS:
        graph.add_edge(name, "synthesizer")
    graph.add_edge(START, "supervisor")
    graph.add_conditional_edges("supervisor", route_to_agents, [*SPECIALISTS, END])
    graph.add_edge("synthesizer", "verify")
    graph.add_edge("verify", "human_review")
    graph.add_conditional_edges("human_review", route_after_human, ["supervisor", "finalize"])
    graph.add_edge("finalize", END)
    return graph


def build_graph(checkpointer=None):
    return _workflow().compile(checkpointer=MemorySaver() if checkpointer is None else checkpointer)


def build_server_graph():
    return _workflow().compile()
