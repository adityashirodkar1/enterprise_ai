from langchain_core.tools import tool
from decisiongraph.integrations.sec_edgar_client import get_financial_summary

@tool
def get_public_company_financials(ticker: str):
    return get_financial_summary(ticker)

FINANCIAL_AGENT_TOOLS = [
    get_public_company_financials
]
