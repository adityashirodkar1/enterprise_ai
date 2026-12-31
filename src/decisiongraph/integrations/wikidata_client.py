import requests
from typing import Dict, Any
from decisiongraph.config import DEFAULT_USER_AGENT, WIKIDATA_SPARQL_URL

DEFAULT_HEADERS = {
    "User-Agent": DEFAULT_USER_AGENT,
    "Accept": "application/sparql-results+json"
}

def query_wikidata_entity_profile(company_name: str) -> Dict[str, Any]:
    """
    Queries Wikidata for corporate profile, key personnel, parent company, headquarters, and inception year.
    
    Args:
        company_name: Name of the company to query (e.g., 'UiPath', 'Salesforce', 'Celonis').
        
    Returns:
        Structured dictionary containing founding year, CEO, headquarters, website, and subsidiary info.
    """
    sparql_query = f"""
    SELECT ?company ?companyLabel ?inception ?hqLabel ?ceoLabel ?parentLabel WHERE {{
      ?company ?label "{company_name}"@en.
      ?company wdt:P31/wdt:P279* wd:Q4830453. # Instance of enterprise/business
      OPTIONAL {{ ?company wdt:P571 ?inception. }}
      OPTIONAL {{ ?company wdt:P159 ?hq. }}
      OPTIONAL {{ ?company wdt:P169 ?ceo. }}
      OPTIONAL {{ ?company wdt:P749 ?parent. }}
      SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }}
    }}
    LIMIT 5
    """
    
    try:
        response = requests.get(
            WIKIDATA_SPARQL_URL,
            params={"query": sparql_query, "format": "json"},
            headers=DEFAULT_HEADERS,
            timeout=15
        )
        response.raise_for_status()
        results = response.json().get("results", {}).get("bindings", [])
        
        if not results:
            return {"found": False, "message": f"No entity found for '{company_name}' on Wikidata"}
            
        first = results[0]
        return {
            "found": True,
            "company_name": first.get("companyLabel", {}).get("value"),
            "source_url": first.get("company", {}).get("value"),
            "inception_date": first.get("inception", {}).get("value"),
            "headquarters": first.get("hqLabel", {}).get("value"),
            "ceo": first.get("ceoLabel", {}).get("value"),
            "parent_organization": first.get("parentLabel", {}).get("value")
        }
    except Exception as e:
        return {"found": False, "error": f"SPARQL query failed: {str(e)}"}

def query_competitor_acquisitions(company_name: str) -> Dict[str, Any]:
    """
    Finds historical acquisitions made by a specific company to detect strategic expansion and M&A trends.
    
    Args:
        company_name: Name of the acquiring company.
        
    Returns:
        List of acquired companies/entities with acquisition dates if recorded.
    """
    sparql_query = f"""
    SELECT ?acquiredEntityLabel ?date WHERE {{
      ?company ?label "{company_name}"@en.
      ?company wdt:P31/wdt:P279* wd:Q4830453.
      ?company wdt:P1830 ?acquiredEntity. # P1830: owner of / acquired
      OPTIONAL {{ ?company p:P1830 [ pq:P580 ?date ]. }}
      SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }}
    }}
    LIMIT 20
    """
    try:
        response = requests.get(
            WIKIDATA_SPARQL_URL,
            params={"query": sparql_query, "format": "json"},
            headers=DEFAULT_HEADERS,
            timeout=15
        )
        response.raise_for_status()
        bindings = response.json().get("results", {}).get("bindings", [])
        
        acquisitions = [
            {
                "acquired_entity": row.get("acquiredEntityLabel", {}).get("value"),
                "date": row.get("date", {}).get("value")
            }
            for row in bindings
        ]
        return {"company": company_name, "acquisitions_count": len(acquisitions), "acquisitions": acquisitions}
    except Exception as e:
        return {"company": company_name, "error": str(e), "acquisitions": []}
