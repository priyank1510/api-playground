"""
NewsAPI Demo
============
NewsAPI aggregates articles from 150,000+ news sources.

Concepts covered:
  1. Top headlines by category / country
  2. Search everything (full-text search across all articles)
  3. Filtering by source, language, date range
  4. Pagination (page + pageSize)
  5. Rate limiting awareness

Free plan: 100 requests/day, developer use only, no production
Docs: https://newsapi.org/docs
Sign up: https://newsapi.org/register
"""

import os
import requests
from datetime import datetime, timedelta
from dotenv import load_dotenv

load_dotenv()

API_KEY  = os.getenv("NEWS_API_KEY")
BASE_URL = "https://newsapi.org/v2"

HEADERS = {"X-Api-Key": API_KEY}  # Auth via header (alternative: ?apiKey=)


def _get(endpoint: str, params: dict) -> dict | None:
    """Reusable GET with error handling."""
    response = requests.get(f"{BASE_URL}/{endpoint}", params=params,
                            headers=HEADERS, timeout=10)
    data = response.json()
    if response.status_code == 200:
        return data
    else:
        print(f"❌ [{response.status_code}] {data.get('message', 'Unknown error')}")
        return None


def _print_articles(articles: list, limit: int = 3):
    """Pretty-print article summaries."""
    for art in articles[:limit]:
        source = art["source"]["name"]
        title  = art["title"][:80] if art["title"] else "No title"
        url    = art["url"]
        pub    = art.get("publishedAt", "")[:10]
        print(f"  [{pub}] {source} — {title}")
        print(f"  {url}\n")


# ─── 1. TOP HEADLINES ─────────────────────────────────────────────────────────

def top_headlines(category: str = "technology", country: str = "us"):
    """
    GET /top-headlines
    Params:
      - category: business | entertainment | general | health | science | sports | technology
      - country : us | gb | in | ca | au | ...
      - sources : specific source IDs (mutually exclusive with category/country)
    """
    data = _get("top-headlines", {"category": category, "country": country, "pageSize": 5})
    if not data:
        return
    print(f"[Top Headlines] {category.title()} in {country.upper()} ({data['totalResults']} total)\n")
    _print_articles(data["articles"])


# ─── 2. SEARCH EVERYTHING ─────────────────────────────────────────────────────

def search_everything(query: str = "data engineering", days_back: int = 7):
    """
    GET /everything — full-text search across all indexed articles.
    Supports boolean operators: "machine learning" AND python NOT tensorflow
    """
    from_date = (datetime.now() - timedelta(days=days_back)).strftime("%Y-%m-%d")

    data = _get("everything", {
        "q":          query,
        "from":       from_date,
        "language":   "en",
        "sortBy":     "relevancy",  # relevancy | popularity | publishedAt
        "pageSize":   5,
    })
    if not data:
        return
    print(f"[Search] '{query}' — {data['totalResults']} articles found\n")
    _print_articles(data["articles"])


# ─── 3. SPECIFIC SOURCES ──────────────────────────────────────────────────────

def from_specific_sources():
    """
    Filter by source ID (find IDs at https://newsapi.org/sources).
    Useful when you trust specific outlets.
    """
    data = _get("everything", {
        "sources":  "techcrunch,the-verge,wired",
        "q":        "AI OR machine learning",
        "pageSize": 3,
        "language": "en",
    })
    if not data:
        return
    print("[From Sources] TechCrunch + The Verge + Wired\n")
    _print_articles(data["articles"])


# ─── 4. PAGINATION ────────────────────────────────────────────────────────────

def paginated_search(query: str = "cloud computing"):
    """
    NewsAPI paginates with `page` (1-indexed) and `pageSize` (max 100).
    Total pages = ceil(totalResults / pageSize).
    """
    page_size = 2
    for page in range(1, 3):  # Pages 1 and 2
        data = _get("everything", {
            "q":        query,
            "pageSize": page_size,
            "page":     page,
            "language": "en",
            "sortBy":   "publishedAt",
        })
        if not data:
            break
        total = data["totalResults"]
        print(f"[Page {page}] Showing {(page-1)*page_size+1}–{page*page_size} of {total}")
        for art in data["articles"]:
            print(f"  • {art['title'][:70]}")
        print()


# ─── MAIN ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 50)
    print("  NewsAPI Demo")
    print("=" * 50 + "\n")

    top_headlines("technology", "us")
    print("─" * 40)
    search_everything("data engineering")
    print("─" * 40)
    from_specific_sources()
    print("─" * 40)
    paginated_search("cloud computing")
