from decisiongraph.agents.nodes.agent_factory import build_agent_node
from decisiongraph.agents.tools.market_tools import MARKET_AGENT_TOOLS
from decisiongraph.config import MARKET_AGENT_MODEL
from decisiongraph.prompts.system.market_agent_system_prompt import MARKET_AGENT_SYSTEM_PROMPT

market_agent_node = build_agent_node(
    agent_name="Market Agent",
    agent_key="market",
    output_key="market_findings",
    system_prompt=MARKET_AGENT_SYSTEM_PROMPT,
    tools=MARKET_AGENT_TOOLS,
    model=MARKET_AGENT_MODEL,
)
