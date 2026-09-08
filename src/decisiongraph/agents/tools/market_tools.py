from typing import Any, Dict, List
from langchain_core.tools import tool
from decisiongraph.integrations.news_market_events_client import resolve_google_news_url, search_market_events_and_news, web_scrapper
from decisiongraph.integrations.wikidata_client import query_competitor_acquisitions, query_wikidata_entity_profile

@tool
def search_market_news(keyword: str, timespan: str = '3m', max_records: int = 6) -> Dict[str, Any]:
    return search_market_events_and_news(keyword=keyword, timespan=timespan, max_records=max_records)

@tool
def get_company_profile(company_name: str) -> Dict[str, Any]:
    return query_wikidata_entity_profile(company_name)

@tool
def get_company_acquisitions(company_name: str) -> Dict[str, Any]:
    return query_competitor_acquisitions(company_name)

@tool
def resolve_news_article_url(google_news_url: str) -> str:
    resolved = resolve_google_news_url(google_news_url)
    return resolved or "COULD NOT RESOLVE URL"

@tool
def scrape_web_pages(urls: List[str]) -> list:
    return web_scrapper(urls)

MARKET_AGENT_TOOLS = [
    search_market_news,
    get_company_profile,
    get_company_acquisitions,
    resolve_news_article_url,
    scrape_web_pages
]
