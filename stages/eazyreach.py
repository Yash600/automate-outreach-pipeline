"""
Stage 3 — Email Resolution via Prospeo Enrich
Given LinkedIn URLs, resolve verified work email addresses using Prospeo's enrich-person endpoint.
Docs: https://prospeo.io/api-docs/enrich-person

Note: Eazyreach was originally planned here but credits were unavailable.
      Prospeo's enrich endpoint does the same job — LinkedIn URL → verified email.
      This is a cleaner solution as it reduces external dependencies.
"""

import time
import requests
from utils.cache import cache_get, cache_set
from utils.logger import log_info, log_warning

PROSPEO_BASE_URL = "https://api.prospeo.io"

MOCK_DATA_EMAILS = {
    "https://www.linkedin.com/in/alicejohnson": "alice.johnson@brex.com",
    "https://www.linkedin.com/in/bobsmith":     "bob.smith@ramp.com",
    "https://www.linkedin.com/in/carollee":     "carol.lee@mercury.com",
}


def resolve_emails(contacts: list, mock: bool = False, config=None) -> list:
    """
    Input:  [{"name", "first_name", "title", "company", "domain", "linkedin_url", ...}, ...]
    Output: same list but with "email" field added; contacts without email are dropped.

    Uses Prospeo's enrich-person endpoint (LinkedIn URL → verified email).
    """
    enriched = []

    for contact in contacts:
        linkedin_url = contact.get("linkedin_url", "")
        if not linkedin_url:
            log_warning(f"No LinkedIn URL for {contact.get('name')} — skipping")
            continue

        cache_key = f"enrich:{linkedin_url}"

        # Check cache first — never pay twice for same person
        cached = cache_get("email_enrich", cache_key)
        if cached:
            log_info(f"Cached email for {contact.get('name')}")
            contact["email"] = cached["email"]
            enriched.append(contact)
            continue

        if mock:
            email = MOCK_DATA_EMAILS.get(linkedin_url)
            if not email:
                first = contact.get("first_name", "contact").lower()
                domain = contact.get("domain", "example.com")
                email = f"{first}@{domain}"
            cache_set("email_enrich", cache_key, {"email": email})
            contact["email"] = email
            enriched.append(contact)
            continue

        # Real API call — Prospeo enrich-person
        headers = {
            "Content-Type": "application/json",
            "X-KEY": config.PROSPEO_API_KEY,
        }

        payload = {
            "only_verified_email": True,
            "enrich_mobile": False,
            "data": {
                "linkedin_url": linkedin_url,
            }
        }

        for attempt in range(3):
            try:
                resp = requests.post(
                    f"{PROSPEO_BASE_URL}/enrich-person",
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
                    log_warning(f"Prospeo enrich error for {contact.get('name')}: {data.get('error_code')} — skipping")
                    break

                email = data.get("person", {}).get("email", {}).get("email")

                if email:
                    cache_set("email_enrich", cache_key, {"email": email})
                    contact["email"] = email
                    enriched.append(contact)
                    log_info(f"Resolved: {contact.get('name')} → {email}")
                else:
                    log_warning(f"No verified email for {contact.get('name')} — skipping")
                break

            except requests.exceptions.RequestException as e:
                log_warning(f"Prospeo enrich failed (attempt {attempt + 1}/3): {e}")
                if attempt == 2:
                    log_warning(f"Skipping {contact.get('name')} after 3 failures")

        time.sleep(0.5)

    return enriched
