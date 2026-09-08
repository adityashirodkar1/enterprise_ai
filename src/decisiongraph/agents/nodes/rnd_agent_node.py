import os
from langchain_openai import ChatOpenAI
from decisiongraph.agents.nodes.agent_factory import build_agent_node
from decisiongraph.agents.tools.rnd_tools import RND_AGENT_TOOLS
from decisiongraph.config import RND_AGENT_MODEL, OPENROUTER_BASE_API
from dotenv import load_dotenv
from decisiongraph.prompts.system.rnd_agent_system_prompt import RND_AGENT_SYSTEM_PROMPT

load_dotenv(override=True)
openrouter_api_key = os.getenv("OPENROUTER_API_KEY")

llm = ChatOpenAI(temperature=0, model_name=RND_AGENT_MODEL, api_key=openrouter_api_key, base_url=OPENROUTER_BASE_API)

rnd_agent_node = build_agent_node(
    agent_name="R&D Agent",
    agent_key="rnd",
    output_key="rnd_findings",
    system_prompt=RND_AGENT_SYSTEM_PROMPT,
    tools=RND_AGENT_TOOLS,
    llm=llm
)