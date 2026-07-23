# Ingestion Scripts

One-time (or periodic) scripts that populate the S3 bucket with policy
documents so the Bedrock Knowledge Base can index them.

**These are NOT needed for the chatbot to run.** They're only used when you
want to refresh or rebuild the policy document corpus.

## Prerequisites

```bash
# From the project root, with your venv active:
pip install requests beautifulsoup4
```

(boto3 and python-dotenv are already in requirements.txt)

## Usage

### Step 1: Crawl policy links

```bash
cd ingestion
python crawl_policies.py
```

This produces `policy_links.json` — a list of all discovered policy page URLs.

### Step 2: Scrape and upload to S3

```bash
python scrape_policies.py
```

This downloads each page, extracts the text content, and uploads it to
`s3://filestoragedeanzapolicy/foothill-policies/`.

### Step 3: Sync the Knowledge Base

After uploading new documents, go to the AWS Console → Amazon Bedrock →
Knowledge Bases → select your KB (`H1HMELPYOJ`) → click **Sync** to
re-index the new/updated documents.

## Configuration

Both scripts read credentials from `../backend/.env` (same file the
chatbot uses). The S3 bucket and prefix are configured via:

- `S3_BUCKET_NAME` (default: `filestoragedeanzapolicy`)
- `S3_PREFIX` (default: `foothill-policies`)

## Customizing the crawl

Edit `START_URLS` and `ALLOWED_PATHS` in `crawl_policies.py` if the
FHDA website structure changes or you want to crawl additional sections.
