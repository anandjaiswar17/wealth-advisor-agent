"""
Analyzer Agent

Responsibility: Run financial analysis and anomaly detection.
Writes to state: risk_thresholds, transaction_anomalies, portfolio_drifts.
"""

import logging

from agents.state import AdvisorState
from tools.tool_registry import (
    anomaly_detect_portfolio_drift,
    anomaly_detect_transactions,
    risk_get_thresholds,
)

logger = logging.getLogger("wealth_advisor.agent.analyzer")


def analyzer_agent(state: AdvisorState) -> AdvisorState:
    """
    LangGraph node: Analyzer Agent.

    1. Loads risk thresholds for the client's profile.
    2. Runs transaction-level anomaly detection.
    3. Checks portfolio allocation drift.
    """
    client_profile = state.get("client_profile", {})
    transactions = state.get("transactions", [])
    portfolio = state.get("portfolio", {})

    if not client_profile:
        logger.error("[Analyzer] No client_profile in state. Skipping analysis.")
        return {**state, "error": "Analyzer cannot run without client profile."}

    risk_profile = client_profile.get("risk_profile", "moderate")
    logger.info(f"[Analyzer] Running analysis for {client_profile.get('name')} | Profile: {risk_profile}")

    updates: dict = {}

    # --- 1. Load risk thresholds ---
    threshold_result = risk_get_thresholds(risk_profile)
    if not threshold_result["success"]:
        logger.error(f"[Analyzer] Failed to load thresholds: {threshold_result['error']}")
        return {**state, "error": threshold_result["error"]}
    thresholds = threshold_result["data"]
    updates["risk_thresholds"] = thresholds

    # --- 2. Transaction anomaly detection ---
    if transactions:
        txn_anomaly_result = anomaly_detect_transactions(transactions, client_profile, thresholds)
        updates["transaction_anomalies"] = txn_anomaly_result["data"] if txn_anomaly_result["success"] else []
        logger.info(f"[Analyzer] Transaction anomalies found: {len(updates['transaction_anomalies'])}")
    else:
        updates["transaction_anomalies"] = []
        logger.info("[Analyzer] No transactions to analyze.")

    # --- 3. Portfolio drift detection ---
    if portfolio:
        drift_result = anomaly_detect_portfolio_drift(portfolio, risk_profile, thresholds)
        updates["portfolio_drifts"] = drift_result["data"] if drift_result["success"] else []
        logger.info(f"[Analyzer] Portfolio drift alerts: {len(updates['portfolio_drifts'])}")
    else:
        updates["portfolio_drifts"] = []
        logger.info("[Analyzer] No portfolio data to check.")

    logger.info(
        f"[Analyzer] Analysis complete. "
        f"Anomalies: {len(updates['transaction_anomalies'])} | "
        f"Drifts: {len(updates['portfolio_drifts'])}"
    )
    return {**state, **updates}