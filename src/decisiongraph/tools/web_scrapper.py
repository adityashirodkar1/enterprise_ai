import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
 
 
def scrape(url: str, timeout: int = 10) -> dict:
    """
    Fetch a URL and extract useful information from the page.
 
    Args:
        url: The webpage to scrape (must include http:// or https://).
        timeout: Request timeout in seconds.
 
    Returns:
        A dict with keys:
            url            - the final URL (after redirects)
            status_code    - HTTP status code
            title          - page <title>
            meta_description - content of <meta name="description">
            headings       - list of {"tag": "h1"/"h2"/..., "text": ...}
            links          - list of absolute URLs found in <a href="">
            text           - all visible text on the page, cleaned up
 
    Raises:
        requests.exceptions.RequestException: on network errors, bad status codes, etc.
        ValueError: if the URL is invalid.
    """
    parsed = urlparse(url)
    if not parsed.scheme or not parsed.netloc:
        raise ValueError(f"Invalid URL: {url!r} (must include http:// or https://)")
 
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0 Safari/537.36"
        )
    }
 
    response = requests.get(url, headers=headers, timeout=timeout)
    response.raise_for_status()  # raises an exception on 4xx/5xx status codes
 
    soup = BeautifulSoup(response.text, "html.parser")
 
    # Title
    title = soup.title.get_text(strip=True) if soup.title else None
 
    # Meta description
    meta_tag = soup.find("meta", attrs={"name": "description"})
    meta_description = meta_tag["content"].strip() if meta_tag and meta_tag.get("content") else None
 
    # Headings
    headings = [
        {"tag": tag.name, "text": tag.get_text(strip=True)}
        for tag in soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6"])
        if tag.get_text(strip=True)
    ]
 
    # Links (converted to absolute URLs, deduplicated, in original order)
    seen = set()
    links = []
    for a in soup.find_all("a", href=True):
        absolute = urljoin(response.url, a["href"])
        if absolute not in seen:
            seen.add(absolute)
            links.append(absolute)
 
    # Visible text: strip out script/style tags, then collapse whitespace
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    raw_text = soup.get_text(separator="\n")
    lines = [line.strip() for line in raw_text.splitlines()]
    text = "\n".join(line for line in lines if line)
 
    return {
        "url": response.url,
        "status_code": response.status_code,
        "title": title,
        "meta_description": meta_description,
        "text": text,
    }