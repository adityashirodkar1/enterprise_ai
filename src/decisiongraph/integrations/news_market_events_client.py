from ast import List
import requests
import urllib.parse
from googlenewsdecoder import gnewsdecoder
import time
import xml.etree.ElementTree as ET
from typing import Dict, Any, List
from decisiongraph.config import DEFAULT_USER_AGENT
from decisiongraph.integrations.web_scrapper_client import scrape

def search_market_events_and_news(keyword: str, max_records: int = 6, timespan: str = "3m", hl: str = "en-US", gl: str = "US", ceid: str = "US:en") -> Dict[str, Any]:
    """
    Queries real-time global news coverage, regulatory announcements, and market sentiment events.
    Uses the Google News RSS endpoint for high reliability.
    
    Args:
        keyword: Query topic (e.g., 'EU AI Act compliance SaaS', 'Enterprise agentic workflow').
        max_records: Maximum number of news stories to extract.
        timespan: Search timeframe (e.g., '1h', '1d', '7d', '1m', '3m', '1y').
        
    Returns:
        Structured list of news articles, dates, source domains, and tone indicators.
    """
    # Google News supports the 'when:' operator to filter by time natively
    search_term = f"{keyword} when:{timespan}"
    encoded_query = urllib.parse.quote(search_term)
    
    # Construct the RSS URL for US English. 
    # hl=language, gl=geolocation, ceid=country edition id
    rss_url = f"https://news.google.com/rss/search?q={encoded_query}&hl={hl}&gl={gl}&ceid={ceid}"
    
    headers = {
        "User-Agent": DEFAULT_USER_AGENT
    }

    try:
        response = requests.get(rss_url, headers=headers, timeout=12)
        response.raise_for_status()
        
        # Parse the XML RSS feed
        root = ET.fromstring(response.text)
        
        articles = []
        # News articles are located under the <channel><item> tags
        for item in root.findall('./channel/item')[:max_records]:
            title_node = item.find('title')
            link_node = item.find('link')
            date_node = item.find('pubDate')
            source_node = item.find('source')
            
            articles.append({
                "title": title_node.text if title_node is not None else "No Title",
                "url": link_node.text if link_node is not None else "",
                "published_at": date_node.text if date_node is not None else "",
                "source_domain": source_node.text if source_node is not None else "Unknown",
                "language": "en"
            })
            
        return {
            "search_query": keyword,
            "timespan": timespan,
            "article_count": len(articles),
            "articles": articles
        }
    except Exception as e:
        return {"search_query": keyword, "error": f"News retrieval failed: {str(e)}", "articles": []}


def resolve_google_news_url(google_url: str, retries: int = 2, delay: float = 1.0) -> str | None:
    """
    Converts a news.google.com/rss/articles/... redirect URL into the real
    publisher URL (e.g. barchart.com/story/...).
 
    Returns None if decoding fails after retries.
    """
    for attempt in range(retries):
        try:
            result = gnewsdecoder(google_url, interval=1)
            if result.get("status"):
                return result["decoded_url"]
        except Exception:
            pass
        time.sleep(delay)
    return None
    

def web_scrapper(urls: List[str]):
    scrapped_result = []
    for url in urls:
        scrapped_result.append(scrape(url))
    
    return scrapped_result

