import requests
from typing import Any, Dict
from decisiongraph.config import DEFAULT_USER_AGENT

# SEC EDGAR requires a User-Agent in the format: Sample Company Name AdminContact@<sample company domain>.com

def get_sec_company_cik(ticker_or_name: str, user_agent: str = DEFAULT_USER_AGENT) -> Dict[str, Any]:
    """
    Looks up the Central Index Key (CIK) and company details for a given stock ticker or company name.
    
    Args:
        ticker_or_name: Stock ticker symbol (e.g., 'MSFT', 'CRM') or company name.
        user_agent: User-Agent header complying with SEC guidelines.
        
    Returns:
        Dict containing CIK, standardized company name, and ticker.
    """
    ticker = ticker_or_name.upper().strip()
    if not ticker:
        return {"found": False, "error": "A ticker or company name is required."}
    url = "https://www.sec.gov/files/company_tickers.json"
    headers = {"User-Agent": user_agent}

    try:
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        exact = [entry for entry in data.values() if entry.get("ticker") == ticker]
        if not exact:
            exact = [entry for entry in data.values() if entry.get("title", "").upper() == ticker]
        if not exact:
            return {"found": False, "error": f"No exact ticker or title match for '{ticker_or_name}'"}
        entry = exact[0]
        return {
            "found": True,
            "cik": str(entry["cik_str"]).zfill(10),
            "ticker": entry.get("ticker"),
            "title": entry.get("title"),
        }
    except Exception as e:
        return {"found": False, "error": str(e)}

def get_sec_company_facts(cik: str, user_agent: str = DEFAULT_USER_AGENT) -> Dict[str, Any]:
    """
    Fetches structured XBRL company facts (Revenue, Net Income, Operating Expenses) for a company.
    
    Args:
        cik: 10-digit padded CIK string.
        user_agent: SEC compliant user-agent string.
        
    Returns:
        Dict containing key financial trends from recent 10-K and 10-Q filings.
    """
    cik_padded = str(cik).zfill(10)
    url = f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik_padded}.json"
    headers = {"User-Agent": user_agent}

    try:
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        facts = data.get("facts", {}).get("us-gaap", {})
        financial_summary = {
            "entity_name": data.get("entityName"),
            "cik": cik_padded,
            "source_url": url,
            "metrics": {}
        }
        
        key_metrics = ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "GrossProfit", "OperatingIncomeLoss", "ResearchAndDevelopmentExpense"]
        
        for metric in key_metrics:
            if metric in facts:
                units = facts[metric].get("units", {})
                usd_data = units.get("USD", [])
                # Get the last 4 reported annual/quarterly periods
                recent_data = [
                    {field: item.get(field) for field in ("form", "fy", "fp", "start", "end", "val", "filed", "accn")}
                    for item in sorted(usd_data, key=lambda fact: (fact.get("end", ""), fact.get("filed", "")))[-4:]
                ]
                financial_summary["metrics"][metric] = recent_data
                
        return {"status": "success", "data": financial_summary}
    except Exception as e:
        return {"status": "error", "message": f"Failed to retrieve SEC facts: {str(e)}"}


def get_financial_summary(target_ticker: str):
    cik_result = get_sec_company_cik(target_ticker)

    if cik_result.get("found"):
        company_cik = cik_result["cik"]
        facts_result = get_sec_company_facts(company_cik)
            
        if facts_result["status"] == "success":
            return facts_result["data"]
        else:
            return f"Error fetching facts: {facts_result['message']}"
    else:
        return f"Error: {cik_result.get('error')}"
