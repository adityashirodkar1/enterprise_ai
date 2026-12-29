from __future__ import annotations

import logging
from typing import Callable, List, Sequence

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage
from langchain_core.tools import BaseTool
from langchain.agents import create_agent

from decisiongraph.agents.llm_output_schema import LLMResponse
from decisiongraph.agents.decision_graph_state import DecisionGraphState, SubQuestion

logger = logging.getLogger(__name__)

# Hard ceiling on ReAct think/act/observe cycles per agent per invocation.
# Prevents one agent looping indefinitely (e.g. retrying a flaky tool) from
# stalling the whole fan-out. Each "step" is roughly one tool call, and
# LangGraph's recursion_limit counts individual node transitions, hence *2.
MAX_REACT_STEPS = 25

def build_agent_node(agent_name: str, agent_key: str, output_key: str, system_prompt: str, tools: Sequence[BaseTool], llm: BaseChatModel) -> Callable[[DecisionGraphState], dict]:
    react_agent = create_agent(model=llm, tools=list(tools), system_prompt=system_prompt, response_format=LLMResponse)

    def node(state: DecisionGraphState) -> dict:
        query = state.get("query")
        all_sub_questions: List[SubQuestion] = state.get("sub_questions")

        assigned = [sq["text"] for sq in all_sub_questions if sq.get("agent", "").lower() == agent_key.lower()]

        print(f"Assigned: {assigned}, all_sub_questions: {all_sub_questions}")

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

        logger.info("[%s] starting investigation", agent_name)
        logger.info("[%s] %d sub-question(s) assigned: %s", agent_name, len(assigned), assigned)

        print(f"Task: {task}")
        try:
            result = react_agent.invoke(
                {"messages": [HumanMessage(content=task)]},
                config={"recursion_limit": MAX_REACT_STEPS * 2},
            )
            print(f"Result: {result}")
        except Exception as exc:  # noqa: BLE001 — degrade to a data_gap, never crash the graph
            logger.exception("[%s] investigation failed", agent_name)
            return {
                output_key: LLMResponse(
                    findings=(
                        f"{agent_name} could not complete its investigation due to a tool "
                        "or runtime error. No conclusions below should be treated as "
                        "researched — this is a gap, not an absence of relevant data."
                    ),
                    referrences=[],
                    data_gaps=f"Investigation error: {exc}",
                    is_confidential=False  # Make sure this line exists!
                )
            }

        response: LLMResponse = result["structured_response"]
        logger.info(
            "[%s] completed — findings length=%d, %d reference(s), data_gaps=%r",
            agent_name,
            len(response.findings),
            len(response.referrences),
            response.data_gaps,
        )

        return {output_key: response}

    return node
