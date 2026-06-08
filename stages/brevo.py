"""
Stage 4 — Brevo
Send a personalized cold outreach email to each resolved contact.
Docs: https://developers.brevo.com/docs/send-a-transactional-email
"""

import time
import requests
from utils.logger import log_info, log_warning, log_success

BREVO_BASE_URL = "https://api.brevo.com/v3"


def _build_email_html(contact: dict, sender_name: str) -> str:
    first_name = contact.get("first_name") or contact.get("name", "there").split()[0]
    company = contact.get("company", "your company")
    title = contact.get("title", "")

    return f"""
<html>
<body style="font-family: Arial, sans-serif; font-size: 15px; color: #222; line-height: 1.6; max-width: 600px;">
  <p>Hi {first_name},</p>

  <p>
    I came across {company} and was genuinely impressed by what your team is building
    {"as " + title if title else ""}. The focus and execution are hard to miss.
  </p>

  <p>
    I'm reaching out because I think there's a real opportunity to help {company} scale
    its outreach — automating the entire sourcing-to-mailing workflow so your team
    spends zero time on manual prospecting.
  </p>

  <p>
    We've built a pipeline that takes a single company domain as input and delivers
    verified, personalized outreach to decision-makers at lookalike companies — fully
    automated, end to end.
  </p>

  <p>
    Would it make sense to connect for a quick 15-minute call this week? Happy to
    show you a live demo.
  </p>

  <p>
    Best,<br/>
    <strong>{sender_name}</strong>
  </p>

  <p style="font-size: 12px; color: #999;">
    If this isn't relevant, just reply and I'll make sure you're not contacted again.
  </p>
</body>
</html>
""".strip()


def _build_email_subject(contact: dict) -> str:
    company = contact.get("company", "your company")
    return f"Quick idea for {company}'s outreach"


def send_outreach(contacts: list, sender_domain: str, mock: bool = False, config=None) -> dict:
    """
    Sends a personalized email to each contact via Brevo.
    Returns {"sent": int, "failed": int}
    """
    sent = 0
    failed = 0

    if mock:
        log_info("Mock mode — simulating email sends (no real emails sent)")
        for contact in contacts:
            log_success(f"[MOCK] Would send to {contact.get('email')} ({contact.get('name')})")
            sent += 1
        return {"sent": sent, "failed": 0}

    headers = {
        "accept": "application/json",
        "content-type": "application/json",
        "api-key": config.BREVO_API_KEY,
    }

    sender_name = config.BREVO_SENDER_NAME or "Yash Vardhan Malik"
    sender_email = config.BREVO_SENDER_EMAIL

    for contact in contacts:
        email = contact.get("email")
        name = contact.get("name", "")

        if not email:
            log_warning(f"No email for {name} — skipping")
            failed += 1
            continue

        payload = {
            "sender": {
                "name": sender_name,
                "email": sender_email,
            },
            "to": [{"email": email, "name": name}],
            "subject": _build_email_subject(contact),
            "htmlContent": _build_email_html(contact, sender_name),
        }

        for attempt in range(3):
            try:
                resp = requests.post(
                    f"{BREVO_BASE_URL}/smtp/email",
                    headers=headers,
                    json=payload,
                    timeout=30,
                )

                if resp.status_code == 429:
                    wait = 2 ** attempt
                    log_warning(f"Rate limited by Brevo. Retrying in {wait}s...")
                    time.sleep(wait)
                    continue

                resp.raise_for_status()
                log_success(f"Sent → {email} ({name})")
                sent += 1
                break

            except requests.exceptions.RequestException as e:
                log_warning(f"Failed to send to {email} (attempt {attempt + 1}/3): {e}")
                if attempt == 2:
                    log_warning(f"Giving up on {email}")
                    failed += 1

        time.sleep(0.3)  # Stay well within Brevo rate limits

    return {"sent": sent, "failed": failed}
