from typing import Any, Dict
from langchain_core.tools import tool
from decisiongraph.integrations.github_tech_traction_client import query_tech_developer_traction
from decisiongraph.integrations.openalex_research_papers_client import search_academic_research_trends

@tool
def analyze_developer_traction(tech_keyword: str) -> Dict[str, Any]:
    return query_tech_developer_traction(tech_keyword)

@tool
def search_research_papers(topic_query: str, publication_year_gte: int = 2024, limit: int = 5) -> Dict[str, Any]:
    return search_academic_research_trends(topic_query, publication_year_gte, limit=limit)

RND_AGENT_TOOLS = [
    analyze_developer_traction,
    search_research_papers
]