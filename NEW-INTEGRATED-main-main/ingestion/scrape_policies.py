"""
scrape_policies.py

Reads policy_links.json (produced by crawl_policies.py), downloads each
page's text content, and uploads the resulting documents to your S3 bucket
so that the Bedrock Knowledge Base can sync/index them.

This is a ONE-TIME (or periodic) data-ingestion step. The live chatbot
does NOT call this at runtime.

Usage:
    cd ingestion
    python scrape_policies.py

Prerequisites:
    - Run crawl_policies.py first (to generate policy_links.json)
    - AWS credentials configured (same .env as the backend)
    - S3 bucket must already exist
"""

import json
import os
import re
import time

import boto3
import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv

# Load credentials from the backend .env
load_dotenv(os.path.join(os.path.dirname(__file__), "..", "backend", ".env"))

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

REGION = os.getenv("AWS_REGION", "us-west-2")
S3_BUCKET = os.getenv("S3_BUCKET_NAME", "filestoragedeanzapolicy")
S3_PREFIX = os.getenv("S3_PREFIX", "foothill-policies")

LINKS_FILE = os.path.join(os.path.dirname(__file__), "policy_links.json")
REQUEST_DELAY = 0.5  # seconds between page downloads


# ---------------------------------------------------------------------------
# AWS helpers
# ---------------------------------------------------------------------------

def _boto3_kwargs() -> dict:
    kwargs: dict = {"region_name": REGION}
    key = os.getenv("AWS_ACCESS_KEY_ID", "").strip()
    secret = os.getenv("AWS_SECRET_ACCESS_KEY", "").strip()
    token = os.getenv("AWS_SESSION_TOKEN", "").strip()
    if key and secret:
        kwargs["aws_access_key_id"] = key
        kwargs["aws_secret_access_key"] = secret
        if token:
            kwargs["aws_session_token"] = token
    return kwargs


s3_client = boto3.client("s3", **_boto3_kwargs())


# ---------------------------------------------------------------------------
# Scraper
# ---------------------------------------------------------------------------

def clean_text(html: str) -> str:
    """Extract readable text from HTML, collapsing whitespace."""
    soup = BeautifulSoup(html, "html.parser")

    # Remove script/style elements
    for tag in soup(["script", "style", "nav", "header", "footer"]):
        tag.decompose()

    # Get main content area if possible
    main = soup.find("main") or soup.find("div", {"id": "content"}) or soup.body
    if not main:
        return ""

    text = main.get_text(separator="\n")
    # Collapse multiple blank lines
    text = re.sub(r"\n{3,}", "\n\n", text)
    # Strip leading/trailing whitespace per line
    lines = [line.strip() for line in text.splitlines()]
    return "\n".join(lines).strip()


def slugify(text: str) -> str:
    """Convert a title to a safe filename."""
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-")[:100]


def scrape_and_upload(links: list[dict]):
    """Download each policy page, extract text, upload to S3."""
    session = requests.Session()
    session.headers.update({
        "User-Agent": "FoothillPolicyOwl-Scraper/1.0 (internal academic project)"
    })

    uploaded = 0
    skipped = 0

    for i, entry in enumerate(links, 1):
        url = entry["url"]
        title = entry.get("title", url)
        print(f"  [{i}/{len(links)}] {title[:60]}...")

        try:
            resp = session.get(url, timeout=15)
            resp.raise_for_status()
        except requests.RequestException as e:
            print(f"    SKIP (download error): {e}")
            skipped += 1
            continue

        text = clean_text(resp.text)
        if len(text) < 100:
            print(f"    SKIP (too short: {len(text)} chars)")
            skipped += 1
            continue

        # Prepend title as a header for context
        document = f"# {title}\n\nSource: {url}\n\n{text}"

        # Upload to S3
        filename = f"{slugify(title)}.txt"
        s3_key = f"{S3_PREFIX}/{filename}"

        try:
            s3_client.put_object(
                Bucket=S3_BUCKET,
                Key=s3_key,
                Body=document.encode("utf-8"),
                ContentType="text/plain; charset=utf-8",
            )
            uploaded += 1
        except Exception as e:
            print(f"    ERROR uploading to S3: {e}")
            skipped += 1
            continue

        time.sleep(REQUEST_DELAY)

    print(f"\nDone. Uploaded: {uploaded}, Skipped: {skipped}")
    print(f"Files are in s3://{S3_BUCKET}/{S3_PREFIX}/")
    print("\nNext step: sync your Bedrock Knowledge Base to pick up the new documents.")


def main():
    if not os.path.exists(LINKS_FILE):
        print(f"ERROR: {LINKS_FILE} not found.")
        print("Run crawl_policies.py first to generate the links file.")
        return

    with open(LINKS_FILE, "r", encoding="utf-8") as f:
        links = json.load(f)

    print(f"Loaded {len(links)} policy links from {LINKS_FILE}")
    print(f"Target: s3://{S3_BUCKET}/{S3_PREFIX}/")
    print()
    scrape_and_upload(links)


if __name__ == "__main__":
    main()
