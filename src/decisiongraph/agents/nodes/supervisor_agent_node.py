import logging
import os
from typing import List
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from decisiongraph.agents.decision_graph_state import DecisionGraphState, SubQuestion
from decisiongraph.agents.llm_output_schema import SupervisorPlan
from decisiongraph.config import OPENROUTER_BASE_API, SUPERVISOR_AGENT_MODEL
from dotenv import load_dotenv
from decisiongraph.prompts.system.supervisor_system_prompt import SUPERVISOR_SYSTEM_PROMPT

logger = logging.getLogger(__name__)

load_dotenv(override=True)
openrouter_api_key = os.getenv("OPENROUTER_API_KEY")

def supervisor_agent_node(state: DecisionGraphState):
    query = state.get("query")
    critique_notes = state.get("critique_notes", [])
    revision_count = state.get("revision_count", 0)
    is_revision = bool(critique_notes) and revision_count > 0
    logger.info(
        "[Supervisor] starting (%s, revision_count=%d, query=%r)",
        "revision" if is_revision else "initial pass",
        revision_count,
        query,
    )

    llm = ChatOpenAI(model=SUPERVISOR_AGENT_MODEL, temperature=0, api_key=openrouter_api_key, base_url=OPENROUTER_BASE_API)
    structured_llm = llm.with_structured_output(SupervisorPlan)

    if is_revision:
        execution_context = (
            f"This is Revision Loop #{revision_count}.\n"
            f"The previous draft was rejected with the following critiques:\n"
            f"{chr(10).join(['- ' + note for note in critique_notes])}\n\n"
            f"Modify your agent prompts to explicitly target and resolve these gaps. "
            f"Only assign tasks to the agents needed to fix the critiques."
        )
    else:
        execution_context = "This is the initial investigation pass. Break down the query comprehensively."

    prompt = ChatPromptTemplate.from_messages([
        ("system", SUPERVISOR_SYSTEM_PROMPT),
        ("user", (
            "Executive Query: {query}\n\n"
            "Execution Phase Context:\n{execution_context}\n\n"
            "Generate the strategic investigation plan."
        ))
    ])

    chain = prompt | structured_llm
    response: SupervisorPlan = chain.invoke({
        "query": query,
        "execution_context": execution_context
    })

    sub_questions: List[SubQuestion] = [{"agent": task.agent, "text": task.text} for task in response.sub_questions]
    assigned_agents = sorted({sq["agent"] for sq in sub_questions})
    logger.info(
        "[Supervisor] created %d task(s) for agents %s (revision_count=%d)",
        len(sub_questions),
        assigned_agents,
        revision_count,
    )
    for sq in sub_questions:
        logger.info("[Supervisor] task -> %s: %s", sq["agent"], sq["text"])

    return {
        "sub_questions": sub_questions,
        "revision_count": revision_count + 1 if is_revision else revision_count,
        "critique_notes": [],
    }
