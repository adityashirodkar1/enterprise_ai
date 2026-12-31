import logging

from decisiongraph.agents.decision_graph_state import DecisionGraphState
from decisiongraph.local_model import LocalModelError
from decisiongraph.retrieval.retriever import answer_question, fetch_context

logger = logging.getLogger(__name__)


def internal_strategy_agent_node(state: DecisionGraphState) -> dict:
    assigned = [task["text"] for task in state["sub_questions"] if task["agent"] == "internal_strategy"]
    task = "\n".join([state["query"], *assigned])
    logger.info("[Internal Strategy] Searching the internal document index")
    docs = fetch_context(state["query"], k=8)
    if state.get("revision_count"):
        logger.info("[Internal Strategy] Running a focused search for the revision")
        focused = fetch_context(task, k=4)
        docs = list({doc.id: doc for doc in [*focused, *docs]}.values())[:8]
    evidence = [
        {
            "source": f"{doc.metadata.get('file_name', 'Internal document')} · chunk {doc.metadata.get('chunk_id', '?')}",
            "excerpt": doc.page_content,
        }
        for doc in docs
    ]
    logger.info("[Internal Strategy] Retrieved %d excerpts — %s",
                len(evidence), ", ".join(item["source"] for item in evidence) or "no sources")
    try:
        result = answer_question(task, docs=docs).model_dump()
    except LocalModelError as exc:
        logger.warning("[Internal Strategy] Could not generate findings — %s", exc)
        result = {"findings": "", "cited_documents": [], "data_gaps": str(exc), "is_confidential": False}
    return {"internal_strategy_findings": result, "internal_strategy_evidence": evidence}
