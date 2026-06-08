# Automated Outreach Pipeline

> **One command. One domain. Verified emails land in real inboxes — fully automated.**

Built as part of the Vocallabs SDE take-home assignment. Takes a single company domain as input and autonomously discovers lookalike companies, finds C-suite and VP decision-makers, resolves their verified work emails, and sends personalized cold outreach — chaining 4 external APIs with zero manual intervention.

```bash
python main.py stripe.com
```

---

## How It Works

The pipeline is a 4-stage data chain. Each stage produces exactly what the next stage consumes.

```
Input: stripe.com
       │
       ▼
┌─────────────────────────────────────────────────────┐
│  Stage 1 — Ocean.io                                 │
│  Semantic lookalike search on seed domain           │
│  Output: 10 similar company domains                 │
│  e.g. adyen.com, razorpay.com, gocardless.com ...   │
└──────────────────────┬──────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────┐
│  Stage 2 — Prospeo Search                           │
│  Finds C-Suite, Founders, VP contacts at those      │
│  companies. All 10 domains in a single API call.    │
│  Output: 25 decision-makers + LinkedIn URLs         │
└──────────────────────┬──────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────┐
│  Stage 3 — Prospeo Enrich                           │
│  LinkedIn URL → verified work email                 │
│  Output: 22 verified email addresses                │
└──────────────────────┬──────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────┐
│  Safety Checkpoint                                  │
│  Rich table — Name, Title, Company, Email           │
│  Explicit [y/N] confirmation before anything fires  │
└──────────────────────┬──────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────┐
│  Stage 4 — Brevo                                    │
│  Personalized HTML cold email per contact           │
│  Output: Emails delivered. Sent: 22, Failed: 0      │
└─────────────────────────────────────────────────────┘
```

---

## Project Structure

```
outreach-pipeline/
├── main.py                  # CLI entry point, orchestrates all stages
├── config.py                # Loads .env, validates required API keys
├── requirements.txt
├── .env.example
├── .gitignore
│
├── stages/
│   ├── ocean.py             # Stage 1 — Ocean.io lookalike search
│   ├── prospeo.py           # Stage 2 — Prospeo person search
│   ├── eazyreach.py         # Stage 3 — Prospeo email enrichment
│   └── brevo.py             # Stage 4 — Brevo email sending
│
├── utils/
│   ├── cache.py             # MD5-keyed JSON cache layer
│   └── logger.py            # Rich-powered terminal output
│
└── cache/                   # Auto-created, gitignored
    ├── ocean/
    ├── prospeo/
    └── email_enrich/
```

---

## Three Ways to Run

### 1. Mock Mode — Zero API calls
Replays hardcoded data through the entire 4-stage flow. Verifies the full pipeline — UI, checkpoint table, banners — without touching a single API or spending a single credit.

```bash
python main.py stripe.com --mock
```

### 2. Dry Run — Real APIs, No Emails
Hits Ocean.io, Prospeo Search, and Prospeo Enrich with real API keys. Shows the full contact table. Stops before Brevo fires. Safe for validating data quality.

```bash
python main.py stripe.com --dry-run
```

### 3. Live Run — Full Pipeline
Everything runs. Emails land in real inboxes.

```bash
python main.py stripe.com
python main.py stripe.com --limit 5 --enrich-limit 10
```

---

## CLI Flags

| Flag                | Default   | Description                            |
|---------------------|-----------|----------------------------------------|
| `domain`            | required  | Seed company domain, e.g. `stripe.com` |
| `--mock`            | off       | Run on static data — no API calls      |
| `--dry-run`         | off       | Run all stages, skip email send        |
| `--limit N`         | 10        | Max lookalike companies to fetch       |
| `--enrich-limit N`  | 10        | Max contacts to enrich (protects credits) |

---

## What's Built Out of the Box

### MD5-Keyed JSON Cache
Every API response is cached to disk the moment it arrives. The cache key is an MD5 hash of the request parameters — domain, limit, LinkedIn URL — so it's deterministic and collision-safe. Subsequent runs read from disk: zero API calls, instant response.

```
cache/ocean/33139f72bc2884fe076380d10cdc697d.json   ← stripe.com:10
cache/prospeo/a7f3...json                            ← razorpay.com:adyen.com:...
cache/email_enrich/c4d2...json                       ← linkedin.com/in/kaneslu
```

This meant the entire pipeline could be built, tested, and demoed without burning through limited API quotas.

### Exponential Backoff on Every API
All four stages implement retry logic with exponential backoff — 3 attempts at 1s, 2s, 4s intervals. A 429 rate limit never crashes the pipeline mid-run.

```python
if resp.status_code == 429:
    wait = 2 ** attempt
    time.sleep(wait)
    continue
```

### Safety Checkpoint
Before Stage 4 fires, the pipeline halts and renders a full Rich table showing every contact's name, title, company, and resolved email. Nothing sends without explicit `[y/N]` confirmation. No accidental mass sends.

### Enrich Limit Guard
Prospeo charges one credit per email resolved. `--enrich-limit` caps how many contacts flow into Stage 3 per run, preventing unintended credit burn when running against domains that return large contact lists.

---

## Setup

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure API keys
```bash
cp .env.example .env
```

Edit `.env`:
```
OCEAN_API_KEY=your_ocean_api_key
PROSPEO_API_KEY=your_prospeo_api_key
BREVO_API_KEY=your_brevo_api_key
BREVO_SENDER_EMAIL=you@yourdomain.com
BREVO_SENDER_NAME=Your Name
```

### 3. API keys — where to get them

| Service | Purpose | Free Tier |
|---------|---------|-----------|
| [Ocean.io](https://app.ocean.io) | Lookalike company search | 300 credits on signup |
| [Prospeo](https://prospeo.io) | People search + email enrichment | 75 credits on signup |
| [Brevo](https://brevo.com) | Transactional email sending | 300 emails/day free |

### 4. Run
```bash
python main.py stripe.com --mock        # verify setup, zero API calls
python main.py stripe.com --dry-run     # validate real data
python main.py stripe.com               # full live run
```

---

## Sample Output

```
  OUTREACH PIPELINE
  Seed domain : stripe.com
  Mode        : DRY RUN (no emails sent)

Stage 1 — Ocean.io
  Finding lookalike companies for 'stripe.com'...
  → Using cached Ocean.io response
  ✓ Found 10 lookalike companies
    → razorpay.com    Razorpay
    → adyen.com       Adyen
    → gocardless.com  GoCardless
    → dlocal.com      DLocal
    ...

Stage 2 — Prospeo
  Finding C-suite / VP decision-makers...
  ✓ Found 25 decision-makers with LinkedIn URLs

Stage 3 — Prospeo Enrich
  Resolving work emails from LinkedIn profiles...
  → Resolved: Kane Lu → kane.lu@adyen.com
  → Resolved: Ariel Gringarten → ariel.gringarten@adyen.com
  → Resolved: Henry Helgeson → henryh@bluesnap.com
  ✓ Resolved 22 verified work emails

  ╭───────────────────────────────────────────────╮
  │ ⚠  SAFETY CHECKPOINT                          │
  │ Review contacts below before emails are sent. │
  ╰───────────────────────────────────────────────╯

  ┌────┬──────────────────┬────────────────────────────────┬──────────┬──────────────────────────────┐
  │ #  │ Name             │ Title                          │ Company  │ Email                        │
  ├────┼──────────────────┼────────────────────────────────┼──────────┼──────────────────────────────┤
  │ 1  │ Kane Lu          │ VP of Enterprise Sales         │ Adyen    │ kane.lu@adyen.com            │
  │ 2  │ Ariel Gringarten │ VP, Enterprise Sales           │ Adyen    │ ariel.gringarten@adyen.com   │
  │ 3  │ Henry Helgeson   │ Chief Executive Officer        │ BlueSnap │ henryh@bluesnap.com          │
  │ .. │ ...              │ ...                            │ ...      │ ...                          │
  └────┴──────────────────┴────────────────────────────────┴──────────┴──────────────────────────────┘

DRY RUN: Stopping before email send. No emails sent.
```

---

## API Authentication Notes

Documented here to save future debugging time — each API uses a different auth convention:

| API | Header | Format |
|-----|--------|--------|
| Ocean.io | `x-api-token` | Raw token |
| Prospeo | `X-KEY` | Raw token |
| Brevo | `api-key` | Raw token |

None of them use `Authorization: Bearer` — a common assumption that causes 403s.

---

## Tech Stack

- **Python 3.11**
- **requests** — HTTP client for all API calls
- **python-dotenv** — environment variable management
- **rich** — terminal UI, colored output, checkpoint table

---

## Author

**Yash Vardhan Malik**  
[yash@yaxhmalik.dev](mailto:yash@yaxhmalik.dev)
