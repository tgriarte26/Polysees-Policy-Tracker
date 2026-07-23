"""
crawl_policies.py

Crawls the Foothill-De Anza board policies website and collects links to
individual policy/procedure pages. Outputs a JSON file (policy_links.json)
that scrape_policies.py then uses to download each page's content.

This is a ONE-TIME (or periodic) data-ingestion step. The live chatbot
does NOT call this at runtime.

Usage:
    cd ingestion
    python crawl_policies.py

Output:
    ingestion/policy_links.json  — list of {"title": ..., "url": ...} objects
"""

import json
import os
import time
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

# Main board policies index page(s) to start crawling from.
# Adjust these if the site structure changes.
START_URLS = [
    "https://www.fhda.edu/about-us/board-policies/index.html",
]

# Only follow links within these path prefixes
ALLOWED_PATHS = ["/about-us/board-policies/"]

# Output file
OUTPUT_FILE = os.path.join(os.path.dirname(__file__), "policy_links.json")

# Be polite: pause between requests
REQUEST_DELAY = 0.5  # seconds


# ---------------------------------------------------------------------------
# Crawler
# ---------------------------------------------------------------------------

def is_allowed(url: str) -> bool:
    """Check if the URL is within the allowed policy paths."""
    parsed = urlparse(url)
    return any(parsed.path.startswith(prefix) for prefix in ALLOWED_PATHS)


def crawl(start_urls: list[str]) -> list[dict]:
    """
    BFS crawl starting from start_urls. Collects all policy page links
    (pages that look like individual policies, not index/navigation pages).
    """
    visited = set()
    to_visit = list(start_urls)
    policy_links = []

    session = requests.Session()
    session.headers.update({
        "User-Agent": "FoothillPolicyOwl-Crawler/1.0 (internal academic project)"
    })

    while to_visit:
        url = to_visit.pop(0)
        if url in visited:
            continue
        visited.add(url)

        print(f"  Crawling: {url}")
        try:
            resp = session.get(url, timeout=15)
            resp.raise_for_status()
        except requests.RequestException as e:
            print(f"    SKIP (error): {e}")
            continue

        soup = BeautifulSoup(resp.text, "html.parser")
        title = soup.title.string.strip() if soup.title and soup.title.string else url

        # Collect this page as a policy link if it's not just an index
        # (heuristic: has substantial text content)
        main_content = soup.find("main") or soup.find("div", {"id": "content"}) or soup.body
        if main_content:
            text_len = len(main_content.get_text(strip=True))
            if text_len > 200:  # not just a nav page
                policy_links.append({"title": title, "url": url})

        # Find more links to follow
        for anchor in soup.find_all("a", href=True):
            href = anchor["href"]
            full_url = urljoin(url, href).split("#")[0].split("?")[0]
            if full_url not in visited and is_allowed(full_url):
                to_visit.append(full_url)

        time.sleep(REQUEST_DELAY)

    return policy_links


def main():
    print(f"Starting crawl from {len(START_URLS)} seed URL(s)...")
    links = crawl(START_URLS)

    # Deduplicate by URL
    seen_urls = set()
    unique_links = []
    for link in links:
        if link["url"] not in seen_urls:
            seen_urls.add(link["url"])
            unique_links.append(link)

    print(f"\nFound {len(unique_links)} policy pages.")
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(unique_links, f, indent=2, ensure_ascii=False)
    print(f"Saved to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
