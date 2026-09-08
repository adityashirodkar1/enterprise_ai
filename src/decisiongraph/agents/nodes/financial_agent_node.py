import os
from langchain_openai import ChatOpenAI
from decisiongraph.agents.nodes.agent_factory import build_agent_node
from decisiongraph.agents.tools.financial_tools import FINANCIAL_AGENT_TOOLS
from decisiongraph.config import FINANCIAL_AGENT_MODEL, OPENROUTER_BASE_API
from dotenv import load_dotenv
from decisiongraph.prompts.system.financial_agent_system_prompt import FINANCIAL_AGENT_SYSTEM_PROMPT

load_dotenv(override=True)
openrouter_api_key = os.getenv("OPENROUTER_API_KEY")

llm = ChatOpenAI(temperature=0, model_name=FINANCIAL_AGENT_MODEL, api_key=openrouter_api_key, base_url=OPENROUTER_BASE_API)

financial_agent_node = build_agent_node(
    agent_name="Financial Agent",
    agent_key="finance",
    output_key="financial_findings",
    system_prompt=FINANCIAL_AGENT_SYSTEM_PROMPT,
    tools=FINANCIAL_AGENT_TOOLS,
    llm=llm
)