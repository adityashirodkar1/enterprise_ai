from typing import List
import logging
from decisiongraph.agents.decision_graph_state import DecisionGraphState, SubQuestion
from decisiongraph.agents.llm_output_schema import LLMInternalResponse
from decisiongraph.retrieval.retriever import answer_question

logger = logging.getLogger(__name__)

def internal_strategy_agent_node(state: DecisionGraphState) -> dict:
    query = state.get("query")
    all_sub_questions: List[SubQuestion] = state.get("sub_questions")

    assigned = [sq["text"] for sq in all_sub_questions if sq.get("agent", "").lower() == "internal strategy agent"]

    if assigned:
        task = (
            f"Business question under investigation: {query}\n\n"
            f"The Supervisor assigned you the following sub-question(s) — "
            "investigate only these:\n" + "\n".join(f"- {q}" for q in assigned)
        )
    else:
        task = (
            f"Business question under investigation: {query}\n\n"
            "No sub-question was specifically assigned to your domain by "
            "the Supervisor. Investigate the parts of this question "
            "relevant to your domain; note in 'data_gaps' if nothing in "
            "your domain applies."
        )

    logger.info("[%s] %d sub-question(s) assigned", "Internal Strategy Agent", len(assigned))

    try:
        result: LLMInternalResponse = answer_question(task)
    except Exception as exc:
        logger.exception("[%s] investigation failed", "Internal Strategy Agent")
        return {
            "internal_strategy_findings": LLMInternalResponse(
                findings=(
                    f"Internal Strategy Agent could not complete its investigation due to a tool "
                    "or runtime error. No conclusions below should be treated as "
                    "researched — this is a gap, not an absence of relevant data."
                ),
                cited_documents=[],
                data_gaps=f"Investigation error: {exc}",
                is_confidential=False
            )
        }

    return {"internal_strategy_findings": result}
    