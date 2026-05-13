"""
Human-in-the-Loop (HITL) Checkpoint

An interrupt node that pauses the graph when anomalies are detected.
The advisor or compliance team can review and approve/override before
the final report is generated.

In production this would integrate with a UI or notification system.
For the demo, it supports both interactive (stdin) and headless (auto-approve) modes.
"""

import logging
import os

from agents.state import AdvisorState

logger = logging.getLogger("wealth_advisor.agent.hitl")


def human_review_checkpoint(state: AdvisorState) -> AdvisorState:
    """
    LangGraph node: Human-in-the-Loop checkpoint.

    If the state has anomalies or drift alerts, pause for human approval.
    Sets state["human_approved"] = True/False.
    """
    anomalies = state.get("transaction_anomalies", [])
    drifts = state.get("portfolio_drifts", [])
    skip = state.get("skip_human_review", False)
    client = state.get("client_profile", {})

    needs_review = len(anomalies) > 0 or len(drifts) > 0

    if not needs_review:
        logger.info("[HITL] No anomalies. Human review not required.")
        return {**state, "human_approved": True}

    if skip:
        logger.info("[HITL] skip_human_review=True. Auto-approving.")
        return {**state, "human_approved": True}

    # --- Interactive review ---
    print("\n" + "=" * 60)
    print("⚠️  HUMAN REVIEW REQUIRED")
    print("=" * 60)
    print(f"Client: {client.get('name')} ({client.get('id')})")
    print(f"Risk Profile: {client.get('risk_profile')}")
    print(f"\nTransaction Anomalies: {len(anomalies)}")
    for a in anomalies:
        print(f"  [{a['date']}] {a['asset']} ₹{a['amount']:,.0f}")
        for flag in a["flags"]:
            print(f"    ⚑ {flag}")
    print(f"\nPortfolio Drift Alerts: {len(drifts)}")
    for d in drifts:
        print(f"  ⚑ {d}")

    print("\nRecommendations Preview:")
    recs = state.get("recommendations", "")
    print(recs[:500] + ("..." if len(recs) > 500 else ""))

    print("\n" + "-" * 60)
    while True:
        choice = input("Approve and proceed? [y]es / [n]o / [e]dit recommendations: ").strip().lower()
        if choice in ("y", "yes"):
            logger.info("[HITL] Human approved the report.")
            return {**state, "human_approved": True}
        elif choice in ("n", "no"):
            logger.info("[HITL] Human rejected the report.")
            return {**state, "human_approved": False}
        elif choice in ("e", "edit"):
            print("Enter revised recommendations (end with a line containing only '---'):")
            lines = []
            while True:
                line = input()
                if line.strip() == "---":
                    break
                lines.append(line)
            new_recs = "\n".join(lines)
            logger.info("[HITL] Human provided revised recommendations.")
            return {**state, "recommendations": new_recs, "human_approved": True}
        else:
            print("Please enter 'y', 'n', or 'e'.")


def should_proceed_after_review(state: AdvisorState) -> str:
    """
    LangGraph conditional edge: determines next node after HITL.
    Returns 'reporter' if approved, 'end' if rejected.
    """
    if state.get("human_approved", False):
        return "reporter"
    return "end"