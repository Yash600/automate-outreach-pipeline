"""
Automated Outreach Pipeline — Vocallabs SDE Assignment
=======================================================
Usage:
  python main.py stripe.com                        # Full live run
  python main.py stripe.com --mock                 # Use cached/mock data (no API calls)
  python main.py stripe.com --dry-run              # All stages, skip email send
  python main.py stripe.com --limit 5              # Cap lookalike companies at 5
  python main.py stripe.com --enrich-limit 10      # Cap contacts enriched (protects credits)
"""

import argparse
import sys

from config import Config
from stages.ocean import find_lookalike_companies
from stages.prospeo import find_decision_makers
from stages.eazyreach import resolve_emails
from stages.brevo import send_outreach
from utils.logger import (
    console, log_stage, log_success, log_error, log_warning, log_checkpoint
)


def parse_args():
    parser = argparse.ArgumentParser(
        description="Automated cold-outreach pipeline: domain → emails sent"
    )
    parser.add_argument("domain", help="Seed company domain, e.g. stripe.com")
    parser.add_argument(
        "--mock", action="store_true",
        help="Replay cached responses — zero API credits consumed"
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Run all stages but skip the final email send"
    )
    parser.add_argument(
        "--limit", type=int, default=10,
        help="Max number of lookalike companies to process (default: 10)"
    )
    parser.add_argument(
        "--enrich-limit", type=int, default=10,
        help="Max contacts to enrich + email (default: 10, protects API credits)"
    )
    return parser.parse_args()


def print_banner(domain: str, mode: str):
    console.print(f"\n[bold white on #1a1a2e]  OUTREACH PIPELINE  [/bold white on #1a1a2e]")
    console.print(f"  Seed domain : [bold cyan]{domain}[/bold cyan]")
    console.print(f"  Mode        : [bold yellow]{mode}[/bold yellow]\n")


def main():
    args = parse_args()

    if args.mock:
        mode = "MOCK (no real API calls)"
    elif args.dry_run:
        mode = "DRY RUN (no emails sent)"
    else:
        mode = "LIVE"

    print_banner(args.domain, mode)

    config = Config()
    try:
        config.validate(mock=args.mock)
    except EnvironmentError as e:
        log_error(str(e))
        sys.exit(1)

    # ── Stage 1: Ocean.io ──────────────────────────────────────────
    log_stage(1, "Ocean.io", f"Finding lookalike companies for '{args.domain}'...")
    try:
        companies = find_lookalike_companies(
            args.domain, limit=args.limit, mock=args.mock, config=config
        )
    except Exception as e:
        log_error(f"Ocean.io stage failed: {e}")
        sys.exit(1)

    if not companies:
        log_error("No lookalike companies found. Check your seed domain or API key.")
        sys.exit(1)

    log_success(f"Found {len(companies)} lookalike companies")
    for c in companies:
        console.print(f"    [dim]→[/dim] {c['domain']}  [dim]{c.get('name', '')}[/dim]")

    # ── Stage 2: Prospeo ───────────────────────────────────────────
    log_stage(2, "Prospeo", "Finding C-suite / VP decision-makers...")
    try:
        contacts = find_decision_makers(companies, mock=args.mock, config=config)
    except Exception as e:
        log_error(f"Prospeo stage failed: {e}")
        sys.exit(1)

    if not contacts:
        log_error("No decision-makers found. Try a broader seed domain.")
        sys.exit(1)

    log_success(f"Found {len(contacts)} decision-makers with LinkedIn URLs")

    # Apply enrich limit to protect API credits
    if len(contacts) > args.enrich_limit:
        log_warning(f"Capping to {args.enrich_limit} contacts (--enrich-limit). {len(contacts) - args.enrich_limit} skipped.")
        contacts = contacts[:args.enrich_limit]

    # ── Stage 3: Prospeo Enrich ────────────────────────────────────
    log_stage(3, "Prospeo Enrich", "Resolving work emails from LinkedIn profiles...")
    try:
        enriched = resolve_emails(contacts, mock=args.mock, config=config)
    except Exception as e:
        log_error(f"Prospeo Enrich stage failed: {e}")
        sys.exit(1)

    if not enriched:
        log_error("No emails resolved. Check Prospeo credits or API key.")
        sys.exit(1)

    log_success(f"Resolved {len(enriched)} verified work emails")

    # ── Safety Checkpoint ──────────────────────────────────────────
    log_checkpoint(enriched)

    if args.dry_run:
        console.print("\n[bold yellow]DRY RUN:[/bold yellow] Stopping before email send. No emails sent.\n")
        sys.exit(0)

    confirm = input("\nSend outreach emails to these contacts? [y/N]: ").strip().lower()
    if confirm != "y":
        console.print("\n[dim]Aborted. No emails sent.[/dim]\n")
        sys.exit(0)

    # ── Stage 4: Brevo ─────────────────────────────────────────────
    log_stage(4, "Brevo", "Sending personalized outreach emails...")
    try:
        results = send_outreach(
            enriched, sender_domain=args.domain, mock=args.mock, config=config
        )
    except Exception as e:
        log_error(f"Brevo stage failed: {e}")
        sys.exit(1)

    # ── Done ───────────────────────────────────────────────────────
    console.print(f"\n[bold green]Pipeline complete.[/bold green]")
    console.print(f"  Sent    : {results['sent']}")
    console.print(f"  Failed  : {results['failed']}\n")


if __name__ == "__main__":
    main()
