import requests
from typing import Dict, Any
from decisiongraph.config import OPENALEX_API_BASE, USER_EMAIL

def search_academic_research_trends(topic_query: str, publication_year_gte: int = 2024, limit: int = 5) -> Dict[str, Any]:
    """
    Searches peer-reviewed papers, citations, and abstracts across computer science and AI domains.
    
    Args:
        topic_query: Research term (e.g., 'Agentic Workflow Automation', 'LLM Code Generation', 'Process Mining').
        publication_year_gte: Filter for works published on or after this year (default 2024).
        limit: Number of top results to return.
        
    Returns:
        List of papers with citation counts, publication dates, author affiliations, and key concept tags.
    """
    params = {
        "search": topic_query,
        "filter": f"from_publication_date:{publication_year_gte}-01-01,type:article|preprint",
        "sort": "cited_by_count:desc",
        "per_page": limit,
        "mailto": USER_EMAIL
    }

    try:
        response = requests.get(OPENALEX_API_BASE, params=params, timeout=12)
        response.raise_for_status()
        data = response.json()
        
        papers = []
        for item in data.get("results", []):
            concepts = [c.get("display_name") for c in item.get("concepts", [])[:4]]
            authors = [a.get("author", {}).get("display_name") for a in item.get("authorships", [])[:3]]
            
            papers.append({
                "id": item.get("id"),
                "title": item.get("title"),
                "publication_year": item.get("publication_year"),
                "cited_by_count": item.get("cited_by_count"),
                "primary_landing_page": (item.get("primary_location") or {}).get("landing_page_url") or item.get("id"),
                "authors": authors,
                "concepts": concepts,
                "open_access": item.get("open_access", {}).get("is_oa", False)
            })
            
        return {
            "query": topic_query,
            "total_relevant_works": data.get("meta", {}).get("count", 0),
            "top_papers": papers
        }
    except Exception as e:
        return {"query": topic_query, "error": str(e), "top_papers": []}
