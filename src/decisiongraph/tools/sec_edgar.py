import json
import requests
from typing import Dict, Any, List, Optional

# SEC EDGAR requires a User-Agent in the format: Sample Company Name AdminContact@<sample company domain>.com
DEFAULT_USER_AGENT = "DecisionGraphAI/1.0 (mailforcoding86@gmail.com)"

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
    url = "https://www.sec.gov/files/company_tickers.json"
    headers = {"User-Agent": user_agent}

    try:
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        for entry in data.values():
            if entry.get("ticker") == ticker or ticker_or_name.lower() in entry.get("title", "").lower():
                # SEC CIKs are 10 digits padded with leading zeros
                cik_padded = str(entry["cik_str"]).zfill(10)
                return {
                    "found": True,
                    "cik": cik_padded,
                    "ticker": entry.get("ticker"),
                    "title": entry.get("title")
                }
        return {"found": False, "error": f"No CIK found for '{ticker_or_name}'"}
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
            "metrics": {}
        }
        
        key_metrics = ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "GrossProfit", "OperatingIncomeLoss", "ResearchAndDevelopmentExpense"]
        
        for metric in key_metrics:
            if metric in facts:
                units = facts[metric].get("units", {})
                usd_data = units.get("USD", [])
                # Get the last 4 reported annual/quarterly periods
                recent_data = [
                    {"form": item.get("form"), "fy": item.get("fy"), "fp": item.get("fp"), "val": item.get("val"), "filed": item.get("filed")}
                    for item in usd_data[-4:]
                ]
                financial_summary["metrics"][metric] = recent_data
                
        return {"status": "success", "data": financial_summary}
    except Exception as e:
        return {"status": "error", "message": f"Failed to retrieve SEC facts: {str(e)}"}


def get_financial_summary(target_ticker: str):
    cik_result = get_sec_company_cik(target_ticker)

    if cik_result.get("found"):
        company_cik = cik_result["cik"]
        company_name = cik_result["title"]
        print(f"Success! Found {company_name} (CIK: {company_cik})")
            
        facts_result = get_sec_company_facts(company_cik)
            
        if facts_result["status"] == "success":
            return facts_result["data"]
        else:
            return f"Error fetching facts: {facts_result['message']}"
    else:
        return f"Error: {cik_result.get('error')}"