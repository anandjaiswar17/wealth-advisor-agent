"""
Reporter Agent

Responsibility: Assemble the final structured report, save to long-term memory.
Writes to state: report.
"""

import json
import logging
import os
from datetime import datetime

from agents.state import AdvisorState
from memory.memory import long_term_memory
from tools.tool_registry import reporting_format_insight

logger = logging.getLogger("wealth_advisor.agent.reporter")

REPORTS_DIR = os.path.join(os.path.dirname(__file__), "..", "logs")


def reporter_agent(state: AdvisorState) -> AdvisorState:
    """
    LangGraph node: Reporter Agent.

    Generates the final structured JSON report and persists key insights
    to long-term memory.
    """
    client_profile = state.get("client_profile", {})
    anomalies = state.get("transaction_anomalies", [])
    drifts = state.get("portfolio_drifts", [])
    recommendations = state.get("recommendations", "No recommendations generated.")

    logger.info(f"[Reporter] Assembling final report for {client_profile.get('name')}")

    result = reporting_format_insight(
        client=client_profile,
        anomalies=anomalies,
        portfolio_drifts=drifts,
        recommendations=recommendations,
    )

    report = result["data"]

    # --- Persist to long-term memory ---
    long_term_memory.save_insight(
        client_id=client_profile["id"],
        insight={
            "report_id": report["report_id"],
            "anomaly_count": len(anomalies),
            "drift_count": len(drifts),
            "requires_human_review": report["requires_human_review"],
        },
    )

    # --- Write report JSON to disk ---
    os.makedirs(REPORTS_DIR, exist_ok=True)
    report_path = os.path.join(REPORTS_DIR, f"{report['report_id']}.json")
    with open(report_path, "w") as f:
        json.dump(report, f, indent=2)
    logger.info(f"[Reporter] Report saved to: {report_path}")

    return {**state, "report": report}