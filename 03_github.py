"""
GitHub REST API Demo
====================
The GitHub API is one of the best-documented public APIs — great for learning.

Concepts covered:
  1. Authenticated vs unauthenticated requests (rate limits differ)
  2. User profile and repos
  3. Searching repositories and code
  4. Repository stats (commits, contributors, languages)
  5. Link headers for pagination (GitHub's pagination style)
  6. Rate limit inspection

Unauthenticated: 60 req/hr  |  Authenticated: 5,000 req/hr
Docs: https://docs.github.com/en/rest
Token: https://github.com/settings/tokens (no scopes needed for public data)
"""

import os
import requests
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

TOKEN    = os.getenv("GITHUB_TOKEN")  # Optional — but recommended
BASE_URL = "https://api.github.com"

HEADERS = {
    "Accept":               "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
}
if TOKEN:
    HEADERS["Authorization"] = f"Bearer {TOKEN}"


def _get(path: str, params: dict = None) -> dict | list | None:
    response = requests.get(f"{BASE_URL}/{path}", headers=HEADERS,
                            params=params or {}, timeout=10)
    if response.status_code == 200:
        return response.json()
    elif response.status_code == 403:
        print("❌ Rate limited or forbidden. Add GITHUB_TOKEN to .env.")
    elif response.status_code == 404:
        print(f"❌ Not found: {path}")
    else:
        print(f"❌ {response.status_code}: {response.json().get('message')}")
    return None


# ─── 1. RATE LIMIT CHECK ──────────────────────────────────────────────────────

def check_rate_limit():
    """Always good to check rate limits before making many calls."""
    data = _get("rate_limit")
    if not data:
        return
    core = data["resources"]["core"]
    search = data["resources"]["search"]
    reset_core = datetime.fromtimestamp(core["reset"]).strftime("%H:%M:%S")
    print(f"[Rate Limit] Core: {core['remaining']}/{core['limit']} (resets {reset_core})")
    print(f"[Rate Limit] Search: {search['remaining']}/{search['limit']}/min")


# ─── 2. USER PROFILE ──────────────────────────────────────────────────────────

def user_profile(username: str = "torvalds"):
    """GET /users/{username} — public profile info."""
    data = _get(f"users/{username}")
    if not data:
        return
    print(f"\n[User] @{data['login']}")
    print(f"  Name       : {data.get('name', 'N/A')}")
    print(f"  Bio        : {(data.get('bio') or 'N/A')[:80]}")
    print(f"  Company    : {data.get('company', 'N/A')}")
    print(f"  Location   : {data.get('location', 'N/A')}")
    print(f"  Followers  : {data['followers']:,}")
    print(f"  Public repos: {data['public_repos']}")
    print(f"  Created    : {data['created_at'][:10]}")


# ─── 3. LIST USER REPOS ───────────────────────────────────────────────────────

def list_repos(username: str = "apache", top_n: int = 5):
    """GET /users/{username}/repos — paginated list of public repos."""
    data = _get(f"users/{username}/repos", {
        "sort":      "stars",       # stars | updated | pushed | full_name
        "direction": "desc",
        "per_page":  top_n,
    })
    if not data:
        return
    print(f"\n[Repos] Top {top_n} repos for @{username} by stars:")
    for repo in data:
        lang = repo.get("language") or "N/A"
        print(f"  ⭐ {repo['stargazers_count']:>6,}  {repo['full_name']} [{lang}]")
        print(f"          {repo.get('description', '')[:70]}")


# ─── 4. SEARCH REPOSITORIES ───────────────────────────────────────────────────

def search_repos(query: str = "data pipeline stars:>500 language:python"):
    """
    GET /search/repositories — full search with qualifiers.
    Qualifiers: language:, stars:>, forks:>, pushed:, topic:, user:
    """
    data = _get("search/repositories", {
        "q":        query,
        "sort":     "stars",
        "per_page": 5,
    })
    if not data:
        return
    print(f"\n[Search] '{query}' → {data['total_count']:,} results")
    for repo in data["items"][:5]:
        print(f"  ⭐ {repo['stargazers_count']:>7,}  {repo['full_name']}")
        print(f"           {(repo.get('description') or '')[:65]}")


# ─── 5. REPO STATS ────────────────────────────────────────────────────────────

def repo_stats(owner: str = "apache", repo: str = "airflow"):
    """Get language breakdown and contributor count for a repo."""
    # Languages (returns bytes per language)
    langs = _get(f"repos/{owner}/{repo}/languages")
    if langs:
        total = sum(langs.values())
        print(f"\n[Languages] {owner}/{repo}")
        for lang, bytes_ in sorted(langs.items(), key=lambda x: -x[1])[:5]:
            pct = bytes_ / total * 100
            print(f"  {lang:20} {pct:.1f}%")

    # Contributors
    contributors = _get(f"repos/{owner}/{repo}/contributors", {"per_page": 3})
    if contributors:
        print(f"\n[Top Contributors]")
        for c in contributors:
            print(f"  @{c['login']:25} {c['contributions']:,} commits")


# ─── 6. PAGINATION WITH LINK HEADER ──────────────────────────────────────────

def paginated_commits(owner: str = "python", repo: str = "cpython"):
    """
    GitHub uses Link headers for pagination (not query params in response body).
    Link: <URL>; rel="next", <URL>; rel="last"
    """
    url = f"{BASE_URL}/repos/{owner}/{repo}/commits"
    params = {"per_page": 3}

    response = requests.get(url, headers=HEADERS, params=params, timeout=10)
    if response.status_code != 200:
        print("❌ Could not fetch commits")
        return

    commits = response.json()
    print(f"\n[Commits] Latest 3 commits to {owner}/{repo}:")
    for c in commits:
        sha     = c["sha"][:7]
        message = c["commit"]["message"].split("\n")[0][:70]
        author  = c["commit"]["author"]["name"]
        date    = c["commit"]["author"]["date"][:10]
        print(f"  {sha}  [{date}]  {author[:20]:20}  {message}")

    # Check pagination
    link_header = response.headers.get("Link", "")
    if 'rel="next"' in link_header:
        print("  ... (more pages available via Link header)")


# ─── MAIN ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 50)
    print("  GitHub REST API Demo")
    print("=" * 50 + "\n")

    check_rate_limit()
    user_profile("torvalds")
    list_repos("apache", top_n=5)
    search_repos("data pipeline stars:>500 language:python")
    repo_stats("apache", "airflow")
    paginated_commits("python", "cpython")
