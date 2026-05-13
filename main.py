#!/usr/bin/env python3
"""
Wealth Advisor Agent — CLI Entry Point

Usage:
    python main.py                       # Interactive: pick a client
    python main.py --client C001         # Run for specific client
    python main.py --client C001 --auto  # Skip human review (headless/batch mode)
    python main.py --all --auto          # Run for all clients (batch)
"""

import argparse
import json
import sys

from logger_config import setup_logging
from orchestrator import run_pipeline
from data.mock_data import CLIENTS

setup_logging()


def print_report(final_state: dict) -> None:
    """Pretty-print the final report to stdout."""
    if final_state.get("error"):
        print(f"\n❌ Pipeline failed: {final_state['error']}")
        return

    report = final_state.get("report")
    if not report:
        print("\n⚠️  No report generated (human review rejected or pipeline incomplete).")
        return

    print("\n" + "=" * 70)
    print(f"  WEALTH ADVISORY REPORT — {report['report_id']}")
    print("=" * 70)
    client = report["client"]
    print(f"  Client      : {client['name']} ({client['id']})")
    print(f"  Risk Profile: {client['risk_profile'].capitalize()}")
    print(f"  Portfolio   : ₹{client['portfolio_value']:,.0f}")
    print(f"  Generated   : {report['generated_at']}")
    print("-" * 70)

    summary = report["anomaly_summary"]
    print(f"\n📊 ANOMALY SUMMARY")
    print(f"   Transaction Anomalies : {summary['transaction_anomalies']}")
    print(f"   Portfolio Drift Alerts: {summary['portfolio_drift_alerts']}")

    if summary["details"]["transactions"]:
        print("\n   ⚑ Transaction Flags:")
        for a in summary["details"]["transactions"]:
            print(f"     [{a['date']}] {a['asset']} — ₹{a['amount']:,.0f}")
            for flag in a["flags"]:
                print(f"       → {flag}")

    if summary["details"]["portfolio"]:
        print("\n   ⚑ Portfolio Drift:")
        for d in summary["details"]["portfolio"]:
            print(f"       → {d}")

    print("\n" + "-" * 70)
    print("📝 RECOMMENDATIONS\n")
    print(report["recommendations"])
    print("\n" + "=" * 70)

    if report["requires_human_review"]:
        print("  ⚠️  This report was flagged for human review.")
    print()


def main():
    parser = argparse.ArgumentParser(description="Wealth Advisor Agent System")
    parser.add_argument("--client", metavar="CLIENT_ID", help="Client ID to process (e.g. C001)")
    parser.add_argument("--all", action="store_true", help="Process all clients in batch")
    parser.add_argument("--auto", action="store_true", help="Skip human-in-the-loop review")
    args = parser.parse_args()

    client_ids: list[str] = []

    if args.all:
        client_ids = list(CLIENTS.keys())
    elif args.client:
        client_ids = [args.client]
    else:
        # Interactive selection
        print("\n🏦 Wealth Advisor Agent System")
        print("-" * 40)
        print("Available clients:")
        for cid, c in CLIENTS.items():
            print(f"  {cid}: {c['name']} ({c['risk_profile']})")
        chosen = input("\nEnter client ID (or 'all'): ").strip()
        if chosen.lower() == "all":
            client_ids = list(CLIENTS.keys())
        else:
            client_ids = [chosen]

    for client_id in client_ids:
        print(f"\n🔄 Processing client: {client_id}")
        final_state = run_pipeline(
            client_id=client_id,
            skip_human_review=args.auto,
        )
        print_report(final_state)


if __name__ == "__main__":
    main()