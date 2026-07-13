"""
Lightweight web search tool using DuckDuckGo's HTML endpoint.
No API key required. Falls back gracefully on network errors.
"""
import requests
from bs4 import BeautifulSoup

_SEARCH_URL = "https://html.duckduckgo.com/html/"
_HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; GenAIAgent/1.0)"}


def web_search(query: str, max_results: int = 5) -> str:
    """
    Search the web via DuckDuckGo and return a formatted list of
    title / snippet / url for the top results.
    """
    try:
        resp = requests.post(
            _SEARCH_URL, data={"q": query}, headers=_HEADERS, timeout=10
        )
        resp.raise_for_status()
    except requests.RequestException as e:
        return f"Error performing web search: {e}"

    soup = BeautifulSoup(resp.text, "html.parser")
    results = []
    for result in soup.select(".result")[:max_results]:
        title_el = result.select_one(".result__title")
        snippet_el = result.select_one(".result__snippet")
        link_el = result.select_one(".result__url")
        title = title_el.get_text(strip=True) if title_el else ""
        snippet = snippet_el.get_text(strip=True) if snippet_el else ""
        url = link_el.get_text(strip=True) if link_el else ""
        if title:
            results.append(f"- {title}\n  {snippet}\n  {url}")

    if not results:
        return f"No results found for query: '{query}'"

    return f"Search results for '{query}':\n" + "\n".join(results)
