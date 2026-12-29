from typing import Any, Dict
from langchain_core.tools import tool
from decisiongraph.integrations.github_tech_traction_client import query_tech_developer_traction
from decisiongraph.integrations.openalex_research_papers_client import search_academic_research_trends

@tool
def analyze_developer_traction(tech_keyword: str) -> Dict[str, Any]:
    """
    Measure open-source developer adoption and momentum for a technology,
    framework, or approach by searching GitHub repositories.

    Use this to gauge how mature/hyped/abandoned a technical approach is —
    e.g. "is 'agentic-workflow' tooling actively maintained and growing, or
    a niche experiment?" High stars + recent updates + active issues suggest
    a healthy ecosystem; high stars + stale `updated_at` suggests hype that
    has cooled.

    Args:
        tech_keyword: Technology or framework name, e.g. 'agentic-workflow',
            'langgraph', 'semantic-kernel'.

    Returns:
        Dict with 'total_matching_repos' and 'top_projects': list of
        {repo_name, stars, forks, open_issues, updated_at, description}.
    """
    return query_tech_developer_traction(tech_keyword)

@tool
def search_research_papers(topic_query: str, publication_year_gte: int = 2024, limit: int = 5) -> Dict[str, Any]:
    """
    Search peer-reviewed papers and preprints for a research topic to gauge
    academic research momentum and identify state-of-the-art techniques or
    risks (e.g. known limitations) relevant to a product decision.

    Use this to check whether a proposed technical direction is backed by
    active research, and to surface citation counts as a rough signal of
    influence/consensus.

    Args:
        topic_query: Research term, e.g. 'Agentic Workflow Automation',
            'LLM Code Generation', 'Process Mining'.
        publication_year_gte: Only include work published on/after this
            year (default 2024, to bias toward current state of the art).
        limit: Number of top (by citation count) papers to return.

    Returns:
        Dict with 'total_relevant_works' and 'top_papers': list of
        {title, publication_year, cited_by_count, primary_landing_page,
        authors, concepts, open_access}.
    """
    return search_academic_research_trends(topic_query, publication_year_gte, limit=limit)

RND_AGENT_TOOLS = [
    analyze_developer_traction,
    search_research_papers
]