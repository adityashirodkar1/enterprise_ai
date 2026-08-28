import requests
from typing import Dict, Any, List

GITHUB_SEARCH_REPOS_URL = "https://api.github.com/search/repositories"

def query_tech_developer_traction(tech_keyword: str) -> Dict[str, Any]:
    """
    Measures open-source developer adoption, repository velocity, and technical traction for emerging tech tools.
    
    Args:
        tech_keyword: Technology or framework name (e.g., 'agentic-workflow', 'semantic-kernel', 'langgraph').
        
    Returns:
        Summary of top repositories, star counts, fork counts, and open issues.
    """
    headers = {"Accept": "application/vnd.github.v3+json"}
    params = {
        "q": f"{tech_keyword} in:name,description,topics",
        "sort": "stars",
        "order": "desc",
        "per_page": 5
    }

    try:
        response = requests.get(GITHUB_SEARCH_REPOS_URL, headers=headers, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        repos = []
        for item in data.get("items", []):
            repos.append({
                "repo_name": item.get("full_name"),
                "stars": item.get("stargazers_count"),
                "forks": item.get("forks_count"),
                "open_issues": item.get("open_issues_count"),
                "updated_at": item.get("updated_at"),
                "description": item.get("description")
            })
            
        return {
            "keyword": tech_keyword,
            "total_matching_repos": data.get("total_count", 0),
            "top_projects": repos
        }
    except Exception as e:
        return {"keyword": tech_keyword, "error": str(e), "top_projects": []}