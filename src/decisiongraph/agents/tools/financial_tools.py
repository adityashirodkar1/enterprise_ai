from langchain_core.tools import tool
from decisiongraph.integrations.sec_edgar_client import get_financial_summary

@tool
def get_public_company_financials(ticker: str):
    """
    One-call convenience tool: look up a publicly traded company by ticker
    and return its recent revenue, gross profit, operating income, and R&D
    expense trends from SEC XBRL filings (10-K/10-Q).

    Prefer this over the two-step lookup unless it fails — then fall back to
    `find_sec_cik` + `get_company_filing_facts` to debug why (e.g. wrong
    ticker, private company with no SEC filings).

    Args:
        ticker: Stock ticker symbol, e.g. "MSFT", "CRM", "SAP". Only works
            for SEC-registered (typically US-listed) companies — private
            companies and most non-US-listed competitors will not be found.

    Returns:
        Dict of {entity_name, cik, metrics: {metric_name: [recent filed
        values]}} on success, or a string error message on failure (e.g. if
        the ticker isn't SEC-registered).
    """
    return get_financial_summary(ticker)

FINANCIAL_AGENT_TOOLS = [
    get_public_company_financials
]
