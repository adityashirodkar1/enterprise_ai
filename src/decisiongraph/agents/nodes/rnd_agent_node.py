from decisiongraph.agents.nodes.agent_factory import build_agent_node
from decisiongraph.agents.tools.rnd_tools import RND_AGENT_TOOLS
from decisiongraph.config import RND_AGENT_MODEL
from decisiongraph.prompts.system.rnd_agent_system_prompt import RND_AGENT_SYSTEM_PROMPT

rnd_agent_node = build_agent_node(
    agent_name="R&D Agent",
    agent_key="rnd",
    output_key="rnd_findings",
    system_prompt=RND_AGENT_SYSTEM_PROMPT,
    tools=RND_AGENT_TOOLS,
    model=RND_AGENT_MODEL,
)
