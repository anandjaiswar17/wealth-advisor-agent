"""
LangGraph State Schema

Single TypedDict that flows through all graph nodes.
Each agent reads what it needs and writes back its slice.
"""

from typing import Any, TypedDict


class AdvisorState(TypedDict, total=False):
    # --- Input ---
    client_id: str                     # Provided by caller

    # --- Data Fetcher outputs ---
    client_profile: dict               # From CRM
    transactions: list[dict]           # Raw transaction list
    portfolio: dict                    # Current allocation
    prior_context: str                 # Long-term memory summary

    # --- Analyzer outputs ---
    risk_thresholds: dict              # Applicable thresholds
    transaction_anomalies: list[dict]  # Flagged transactions
    portfolio_drifts: list[str]        # Allocation drift alerts

    # --- Advisor outputs ---
    recommendations: str              # LLM-generated advisory text
    report: dict                       # Final structured report

    # --- Control flow ---
    human_approved: bool               # Human checkpoint result
    skip_human_review: bool            # Set True to bypass HITL
    error: str | None                  # Any fatal error message

    # --- Session scratchpad ---
    memory: dict[str, Any]             # Short-term memory bucket