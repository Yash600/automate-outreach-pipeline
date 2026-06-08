"""
Stage 1 — Ocean.io
Given a seed domain, find N lookalike companies.
Docs: https://docs.ocean.io/
"""

import time
import requests
from utils.cache import cache_get, cache_set
from utils.logger import log_info, log_warning

OCEAN_BASE_URL = "https://api.ocean.io/v3"

MOCK_DATA = [
    {"domain": "brex.com",       "name": "Brex"},
    {"domain": "ramp.com",       "name": "Ramp"},
    {"domain": "mercury.com",    "name": "Mercury"},
    {"domain": "gusto.com",      "name": "Gusto"},
    {"domain": "rippling.com",   "name": "Rippling"},
    {"domain": "deel.com",       "name": "Deel"},
    {"domain": "remote.com",     "name": "Remote"},
    {"domain": "lattice.com",    "name": "Lattice"},
    {"domain": "culture.io",     "name": "Culture Amp"},
    {"domain": "leapsome.com",   "name": "Leapsome"},
]


def find_lookalike_companies(seed_domain: str, limit: int = 10, mock: bool = False, config=None) -> list:
    """
    Returns a list of dicts: [{"domain": "...", "name": "..."}, ...]
    """
    # Normalize domain — lowercase, strip spaces
    seed_domain = seed_domain.strip().lower()
    cache_key = f"{seed_domain}:{limit}"

    # Check cache first — only use if result is non-empty
    cached = cache_get("ocean", cache_key)
    if cached:
        log_info("Using cached Ocean.io response")
        return cached[:limit]

    if mock:
        log_info("Mock mode — returning sample lookalike companies")
        result = MOCK_DATA[:limit]
        cache_set("ocean", cache_key, result)
        return result

    headers = {
        "x-api-token": config.OCEAN_API_KEY,
        "Content-Type": "application/json",
    }

    payload = {
        "size": limit,
        "companiesFilters": {
            "lookalikeDomains": [seed_domain],
            "excludeDomains": [seed_domain],  # Don't return the seed itself
        },
    }

    for attempt in range(3):
        try:
            resp = requests.post(
                f"{OCEAN_BASE_URL}/search/companies",
                headers=headers,
                json=payload,
                timeout=30,
            )

            if resp.status_code == 429:
                wait = 2 ** attempt
                log_warning(f"Rate limited by Ocean.io. Retrying in {wait}s...")
                time.sleep(wait)
                continue

            resp.raise_for_status()
            data = resp.json()

            companies = []
            for item in data.get("companies", []):
                company = item.get("company", item)
                domain = company.get("domain")
                name = company.get("name", "")
                if domain:
                    companies.append({"domain": domain, "name": name})

            if not companies:
                log_warning(
                    f"Ocean.io returned 0 results for '{seed_domain}'. "
                    "This domain may not be indexed. Try a major SaaS domain like stripe.com, notion.so, linear.app"
                )
                return []   # don't cache empty — allow retry with different domain

            cache_set("ocean", cache_key, companies)
            return companies

        except requests.exceptions.RequestException as e:
            log_warning(f"Ocean.io request failed (attempt {attempt + 1}/3): {e}")
            if attempt == 2:
                raise

    return []
