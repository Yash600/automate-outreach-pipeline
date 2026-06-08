"""
Stage 2 — Prospeo
Given a list of company domains, find C-suite / VP decision-makers + LinkedIn URLs.
Docs: https://prospeo.io/api-docs/search-person
"""

import time
import requests
from utils.cache import cache_get, cache_set
from utils.logger import log_info, log_warning

PROSPEO_BASE_URL = "https://api.prospeo.io"

# Seniority levels we care about
TARGET_SENIORITIES = ["C-Suite", "Founder/Owner", "Vice President"]

MOCK_DATA = [
    {
        "name": "Alice Johnson",
        "first_name": "Alice",
        "title": "CEO",
        "company": "Brex",
        "domain": "brex.com",
        "linkedin_url": "https://www.linkedin.com/in/alicejohnson",
        "person_id": "mock_001",
    },
    {
        "name": "Bob Smith",
        "first_name": "Bob",
        "title": "VP of Sales",
        "company": "Ramp",
        "domain": "ramp.com",
        "linkedin_url": "https://www.linkedin.com/in/bobsmith",
        "person_id": "mock_002",
    },
    {
        "name": "Carol Lee",
        "first_name": "Carol",
        "title": "CTO",
        "company": "Mercury",
        "domain": "mercury.com",
        "linkedin_url": "https://www.linkedin.com/in/carollee",
        "person_id": "mock_003",
    },
]


def find_decision_makers(companies: list, mock: bool = False, config=None) -> list:
    """
    Input:  [{"domain": "...", "name": "..."}, ...]
    Output: [{"name", "first_name", "title", "company", "domain", "linkedin_url", "person_id"}, ...]
    """
    domains = [c["domain"] for c in companies]
    cache_key = ":".join(sorted(domains))

    cached = cache_get("prospeo", cache_key)
    if cached:
        log_info("Using cached Prospeo response")
        return cached

    if mock:
        log_info("Mock mode — returning sample decision-makers")
        cache_set("prospeo", cache_key, MOCK_DATA)
        return MOCK_DATA

    headers = {
        "Content-Type": "application/json",
        "X-KEY": config.PROSPEO_API_KEY,
    }

    all_contacts = []
    seen_ids = set()

    # Prospeo allows up to 500 domains per search request
    BATCH_SIZE = 50
    domain_batches = [domains[i:i+BATCH_SIZE] for i in range(0, len(domains), BATCH_SIZE)]
    domain_map = {c["domain"]: c["name"] for c in companies}

    for batch in domain_batches:
        payload = {
            "page": 1,
            "filters": {
                "company": {
                    "websites": {
                        "include": batch
                    }
                },
                "person_seniority": {
                    "include": TARGET_SENIORITIES
                }
            }
        }

        for attempt in range(3):
            try:
                resp = requests.post(
                    f"{PROSPEO_BASE_URL}/search-person",
                    headers=headers,
                    json=payload,
                    timeout=30,
                )

                if resp.status_code == 429:
                    wait = 2 ** attempt
                    log_warning(f"Rate limited by Prospeo. Retrying in {wait}s...")
                    time.sleep(wait)
                    continue

                resp.raise_for_status()
                data = resp.json()

                if data.get("error"):
                    log_warning(f"Prospeo error: {data.get('error_code')}")
                    break

                for result in data.get("results", []):
                    person = result.get("person", {})
                    company_data = result.get("company", {})

                    person_id = person.get("person_id")
                    if not person_id or person_id in seen_ids:
                        continue
                    seen_ids.add(person_id)

                    linkedin_url = person.get("linkedin_url", "")
                    if not linkedin_url:
                        continue  # Can't use Eazyreach without LinkedIn URL

                    domain = company_data.get("domain", "")
                    company_name = company_data.get("name", domain_map.get(domain, ""))

                    all_contacts.append({
                        "name": person.get("full_name", ""),
                        "first_name": person.get("first_name", ""),
                        "title": person.get("current_job_title", ""),
                        "company": company_name,
                        "domain": domain,
                        "linkedin_url": linkedin_url,
                        "person_id": person_id,
                    })
                break  # success, move to next batch

            except requests.exceptions.RequestException as e:
                log_warning(f"Prospeo request failed (attempt {attempt + 1}/3): {e}")
                if attempt == 2:
                    log_warning(f"Skipping batch after 3 failures: {batch[:3]}...")

        time.sleep(0.5)  # Be a good API citizen

    cache_set("prospeo", cache_key, all_contacts)
    return all_contacts
