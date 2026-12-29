from typing import Any, Dict, List
from langchain_core.tools import tool
from decisiongraph.integrations.news_market_events_client import resolve_google_news_url, search_market_events_and_news, web_scrapper
from decisiongraph.integrations.wikidata_client import query_competitor_acquisitions, query_wikidata_entity_profile

@tool
def search_market_news(keyword: str, timespan: str = '3m', max_records: int = 6) -> Dict[str, Any]:
    """
    Search recent global news, regulatory announcements, and market-sentiment
    coverage for a market, product, industry, or regulatory topic.

    Use this to research market-entry conditions, competitor moves,
    regulatory changes (e.g. "EU AI Act compliance SaaS"), analyst
    commentary, or general sentiment around a product or company.

    Args:
        keyword: Topic to search, e.g. "EU AI Act compliance SaaS" or
            "workflow automation Europe market entry".
        timespan: Lookback window: one of '1h', '1d', '7d', '1m', '3m', '1y'.
            Default '3m' is a good balance of recency and coverage.
        max_records: Max number of articles to return (default 6, max ~10
            is reasonable before diminishing returns).

    Returns:
        Dict with 'article_count' and 'articles': a list of
        {title, url, published_at, source_domain}.
        IMPORTANT: 'url' values are Google News redirect links — call
        `resolve_news_article_url` on a URL before passing it to
        `scrape_web_pages`.
    """
    return search_market_events_and_news(keyword=keyword, timespan=timespan, max_records=max_records)

@tool
def get_company_profile(company_name: str) -> Dict[str, Any]:
    """
    Look up a company's public corporate profile from Wikidata: founding
    year, headquarters location, CEO, and parent organization.

    Use this to quickly ground basic facts about a competitor, partner, or
    acquisition target mentioned in the business question, before searching
    news for more current/qualitative context.

    Args:
        company_name: Exact or close company name, e.g. "UiPath", "Celonis",
            "Salesforce".

    Returns:
        Dict with 'found' (bool) and, when found: 'headquarters', 'ceo',
        'parent_organization', 'inception_date'.
    """
    return query_wikidata_entity_profile(company_name)

@tool
def get_company_acquisitions(company_name: str) -> Dict[str, Any]:
    """
    Retrieve a company's historical acquisitions recorded on Wikidata, to
    detect M&A-driven market expansion, consolidation, or entry-via-buyout
    trends in a market.

    Args:
        company_name: Name of the acquiring company.

    Returns:
        Dict with 'acquisitions_count' and 'acquisitions': a list of
        {acquired_entity, date}. An empty list is a normal result and does
        NOT necessarily mean the data is missing — some companies simply
        haven't made recorded acquisitions.
    """
    return query_competitor_acquisitions(company_name)

@tool
def resolve_news_article_url(google_news_url: str) -> str:
    """
    Resolve a news.google.com redirect URL into the real publisher URL so it
    can be scraped for full article text.

    Call this on any URL that came back from a news-search tool before
    passing it to `scrape_web_pages` — Google News RSS links are redirects,
    not the actual article URL.

    Args:
        google_news_url: A URL of the form
            "https://news.google.com/rss/articles/...".

    Returns:
        The decoded publisher URL as a plain string, or the literal string
        "COULD_NOT_RESOLVE_URL" if decoding failed after retries.
    """
    resolved = resolve_google_news_url(google_news_url)
    return resolved or "COULD NOT RESOLVE URL"

@tool
def scrape_web_pages(urls: List[str]) -> list:
    """
    Fetch one or more fully-resolved web pages and extract their title,
    meta description, and cleaned visible text.

    Use this to read full article/report/documentation content when a
    headline or abstract alone isn't enough evidence for a claim. Do NOT
    pass news.google.com redirect links here — resolve them first with
    `resolve_news_article_url`.

    Args:
        urls: List of absolute http(s) URLs. Prefer 2-3 at a time to keep
            latency reasonable; a failed URL will simply raise inside that
            slot rather than silently omitting results, so keep the list
            short and high-value.

    Returns:
        List of dicts, one per URL, with keys: url, status_code, title,
        meta_description, text.
    """
    return web_scrapper(urls)

MARKET_AGENT_TOOLS = [
    search_market_news,
    get_company_profile,
    get_company_acquisitions,
    resolve_news_article_url,
    scrape_web_pages
]
