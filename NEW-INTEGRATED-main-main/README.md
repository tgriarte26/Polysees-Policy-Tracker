# Foothill Policy Owl

Two pieces that run together:

- **`backend/`** — FastAPI (`server.py`) wrapping the exact same Bedrock
  `retrieve()` + `converse()` logic your Streamlit app (`chatbot_app.py`,
  kept here unchanged) already uses. Same knowledge base ID, same model,
  same prompt — nothing about the Bedrock calls changed.
- **`frontend/`** — your `landing.html` page, now actually wired up:
  `chatbot.js` calls the real API instead of the old hardcoded
  keyword-matching demo data.

## One-time setup

```bash
cd foothill-policy-owl
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Copy your **existing, already-populated** `.env` file (the one your
working Streamlit app uses) into `backend/.env`. If you need a template,
`backend/.env.example` lists exactly what's read — same variables as
before, nothing new.

## Running it (two terminals)

**Terminal 1 — the API:**
```bash
cd foothill-policy-owl/backend
source ../.venv/bin/activate
uvicorn server:app --reload --port 8000
```
Leave this running. You should see `Uvicorn running on http://127.0.0.1:8000`.

**Terminal 2 — the frontend:**
```bash
cd foothill-policy-owl/frontend
python3 -m http.server 5500
```

Then open **http://localhost:5500/landing.html** in your browser.

You'll see a small status line under the chat header — green if the API
reached your Knowledge Base, red with the actual error message if not
(same check your Streamlit version ran, just shown here instead).

## Your old Streamlit version still works too

Nothing in `chatbot_app.py` was touched. If you ever want it back:
```bash
cd foothill-policy-owl/backend
streamlit run chatbot_app.py
```

## What to check if something's wrong

- **Red status line, "Can't reach the API"** → Terminal 1 (uvicorn) isn't
  running, or crashed. Check that terminal for the actual Python error.
- **Red status line with an AWS error message** → same credential issue
  you'd see in the Streamlit version — check `backend/.env`.
- **Chat sends but nothing happens** → open the browser console
  (Cmd+Option+J) and check for a CORS or network error.

## Before this goes anywhere public

Two things in `backend/server.py` are set loose for local development and
should be tightened first:
- `allow_origins=["*"]` in the CORS setup should be your actual frontend's
  domain, not `*`.
- `/api/ask` currently returns the raw exception text on failure (matching
  what `chatbot_app.py` already showed in the UI). For a public-facing
  page, consider logging the full error server-side and returning a
  generic "something went wrong" message to the user instead.

## Data ingestion (crawling & scraping)

The `ingestion/` folder contains the scripts that populate your S3 bucket
with policy documents:

```bash
cd ingestion
python crawl_policies.py      # discover policy page URLs → policy_links.json
python scrape_policies.py     # download pages, extract text, upload to S3
```

These are **not** needed for the chatbot to run — only when you want to
refresh the policy documents. After uploading, sync the Knowledge Base in
the AWS Console so it re-indexes the new content.

See `ingestion/README.md` for full details.
