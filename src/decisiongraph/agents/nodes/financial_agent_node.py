from decisiongraph.agents.nodes.agent_factory import build_agent_node
from decisiongraph.agents.tools.financial_tools import FINANCIAL_AGENT_TOOLS
from decisiongraph.config import FINANCIAL_AGENT_MODEL
from decisiongraph.prompts.system.financial_agent_system_prompt import FINANCIAL_AGENT_SYSTEM_PROMPT

financial_agent_node = build_agent_node(
    agent_name="Financial Agent",
    agent_key="financial",
    output_key="financial_findings",
    system_prompt=FINANCIAL_AGENT_SYSTEM_PROMPT,
    tools=FINANCIAL_AGENT_TOOLS,
    model=FINANCIAL_AGENT_MODEL,
)
