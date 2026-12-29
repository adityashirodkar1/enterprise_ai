import logging
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from langchain_core.output_parsers import StrOutputParser
from decisiongraph.agents.decision_graph_state import DecisionGraphState
from decisiongraph.config import SYNTHESISOR_AGENT_MODEL
from decisiongraph.prompts.system.synthesizer_agent_system_prompt import SYNTHESIZER_SYSTEM_PROMPT

logger = logging.getLogger(__name__)

def synthesizer_agent_node(state: DecisionGraphState) -> DecisionGraphState:
    """
    The Fan-In node. Collects all specialist agent findings and 
    synthesizes them into a single, cohesive, citation-backed draft report.
    """
    # 1. Extract the core query and revision state
    query = state.get("query", "No query provided.")
    revision_count = state.get("revision_count", 1)
    logger.info("[Synthesizer] starting draft #%d for query=%r", revision_count, query)

    # We use .get() because in targeted critique loops, some agents might not have been called,
    # though LangGraph's default state management will persist their previous outputs.
    market = state.get("market_findings", "No market data collected.")
    financial = state.get("financial_findings", "No financial data collected.")
    rnd = state.get("rnd_findings", "No R&D data collected.")
    internal = state.get("internal_strategy_findings", "No internal strategy data collected.")
    
    # We wrap them in XML-style tags to clearly demarcate where one agent's data ends and another begins.
    findings_context = f"""
    <MarketFindings>
    {market}
    </MarketFindings>
    
    <FinancialFindings>
    {financial}
    </FinancialFindings>
    
    <RnDFindings>
    {rnd}
    </RnDFindings>
    
    <InternalStrategyFindings>
    {internal}
    </InternalStrategyFindings>
    """

    # Add context if this is a revision (to acknowledge previous critiques)
    revision_context = ""
    if revision_count > 1:
        revision_context = (
            f"Note: This is Draft #{revision_count}. The previous draft had gaps. "
            "Ensure you have incorporated the newly gathered agent data to resolve prior critiques."
        )

    # Initialize LLM and Parser (Using GPT-4o for complex synthesis)
    llm = ChatOpenAI(model=SYNTHESISOR_AGENT_MODEL, temperature=0.3)
    parser = StrOutputParser()
    
    # Build the prompt
    prompt = ChatPromptTemplate.from_messages([
        ("system", SYNTHESIZER_SYSTEM_PROMPT),
        ("user", (
            "Original Executive Query: {query}\n\n"
            "{revision_context}\n\n"
            "AGENT FINDINGS:\n{findings_context}\n\n"
            "Generate the final strategic report."
        ))
    ])
    
    # 7. Execute the chain (Template | LLM | String Parser)
    chain = prompt | llm | parser
    
    final_report = chain.invoke({
        "query": query,
        "revision_context": revision_context,
        "findings_context": findings_context
    })
    
    logger.info("[Synthesizer] completed draft #%d (report length=%d)", revision_count, len(final_report or ""))

    # 8. Update the state with the final report
    return {
        "final_report": final_report
    }