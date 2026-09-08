import os
from langchain_openai import ChatOpenAI
from decisiongraph.agents.nodes.agent_factory import build_agent_node
from decisiongraph.agents.tools.market_tools import MARKET_AGENT_TOOLS
from decisiongraph.config import MARKET_AGENT_MODEL, OPENROUTER_BASE_API
from dotenv import load_dotenv
from decisiongraph.prompts.system.market_agent_system_prompt import MARKET_AGENT_SYSTEM_PROMPT

load_dotenv(override=True)
openrouter_api_key = os.getenv("OPENROUTER_API_KEY")

llm = ChatOpenAI(temperature=0, model_name=MARKET_AGENT_MODEL, api_key=openrouter_api_key, base_url=OPENROUTER_BASE_API)

market_agent_node = build_agent_node(
    agent_name="Market Agent",
    agent_key="market",
    output_key="market_findings",
    system_prompt=MARKET_AGENT_SYSTEM_PROMPT,
    tools=MARKET_AGENT_TOOLS,
    llm=llm
)