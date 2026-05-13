"""
Tool abstraction layer.

All agent tools are defined here as plain functions with a clean interface.
Agents call tools through this module — never depending on raw implementations.
"""

import json
import logging
import random
import time
from datetime import datetime
from typing import Any

from data.mock_data import (
    CLIENTS,
    MARKET_DATA,
    PORTFOLIO_HOLDINGS,
    RISK_THRESHOLDS,
    TRANSACTIONS,
)

logger = logging.getLogger("wealth_advisor.tools")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _simulate_latency(min_ms: int = 20, max_ms: int = 80) -> None:
    """Simulate realistic API latency."""
    time.sleep(random.randint(min_ms, max_ms) / 1000)


def _tool_result(success: bool, data: Any = None, error: str | None = None) -> dict:
    return {"success": success, "data": data, "error": error, "timestamp": datetime.now().isoformat()}


# ---------------------------------------------------------------------------
# CRM Tools
# ---------------------------------------------------------------------------

def crm_get_client(client_id: str) -> dict:
    """Fetch client profile from the CRM API."""
    logger.info(f"[CRM] Fetching client: {client_id}")
    _simulate_latency()
    client = CLIENTS.get(client_id)
    if not client:
        logger.warning(f"[CRM] Client not found: {client_id}")
        return _tool_result(False, error=f"Client '{client_id}' not found in CRM.")
    logger.info(f"[CRM] Found client: {client['name']}")
    return _tool_result(True, data=client)


def crm_list_clients() -> dict:
    """List all clients in the CRM."""
    logger.info("[CRM] Listing all clients")
    _simulate_latency()
    summary = [{"id": c["id"], "name": c["name"], "risk_profile": c["risk_profile"]} for c in CLIENTS.values()]
    return _tool_result(True, data=summary)


# ---------------------------------------------------------------------------
# Financial Data Tools
# ---------------------------------------------------------------------------

def data_get_transactions(client_id: str) -> dict:
    """Retrieve transaction history for a client."""
    logger.info(f"[DATA] Fetching transactions for: {client_id}")
    _simulate_latency()
    txns = TRANSACTIONS.get(client_id)
    if txns is None:
        return _tool_result(False, error=f"No transactions found for client '{client_id}'.")
    logger.info(f"[DATA] Found {len(txns)} transactions")
    return _tool_result(True, data=txns)


def data_get_portfolio(client_id: str) -> dict:
    """Retrieve current portfolio allocation for a client."""
    logger.info(f"[DATA] Fetching portfolio for: {client_id}")
    _simulate_latency()
    portfolio = PORTFOLIO_HOLDINGS.get(client_id)
    if portfolio is None:
        return _tool_result(False, error=f"No portfolio data found for client '{client_id}'.")
    return _tool_result(True, data=portfolio)


def data_get_market_info(asset_name: str) -> dict:
    """Fetch market metadata for a given asset."""
    logger.info(f"[MARKET] Fetching data for asset: {asset_name}")
    _simulate_latency()
    info = MARKET_DATA.get(asset_name)
    if not info:
        return _tool_result(False, error=f"No market data for asset '{asset_name}'.")
    return _tool_result(True, data={**info, "asset": asset_name})


# ---------------------------------------------------------------------------
# Risk & Anomaly Tools
# ---------------------------------------------------------------------------

def risk_get_thresholds(risk_profile: str) -> dict:
    """Get risk thresholds for a given profile type."""
    thresholds = RISK_THRESHOLDS.get(risk_profile)
    if not thresholds:
        return _tool_result(False, error=f"Unknown risk profile: '{risk_profile}'.")
    return _tool_result(True, data=thresholds)


def anomaly_detect_transactions(
    transactions: list[dict],
    client_profile: dict,
    thresholds: dict,
) -> dict:
    """
    Rule-based anomaly detection on transaction list.
    Returns a list of flagged anomalies with reasons.
    """
    logger.info(f"[ANOMALY] Running anomaly detection on {len(transactions)} transactions")
    anomalies = []
    allowed_vol = thresholds.get("allowed_volatility", [])
    max_alt = thresholds.get("max_alternative", 1.0)
    large_txn = thresholds.get("large_transaction", float("inf"))

    for txn in transactions:
        flags = []

        # Rule 1: Large transaction
        if txn["amount"] >= large_txn:
            flags.append(
                f"Large transaction of ₹{txn['amount']:,.0f} exceeds threshold of ₹{large_txn:,.0f}."
            )

        # Rule 2: Asset volatility mismatch
        market = MARKET_DATA.get(txn["asset"])
        if market and market["volatility"] not in allowed_vol and txn["type"] == "buy":
            flags.append(
                f"Asset '{txn['asset']}' has volatility '{market['volatility']}', "
                f"not suitable for {client_profile['risk_profile']} profile."
            )

        # Rule 3: Alternative asset overexposure
        if txn["category"] == "alternative" and max_alt <= 0.10:
            if txn["amount"] > 0.05 * client_profile["portfolio_value"]:
                flags.append(
                    f"Alternative asset purchase of ₹{txn['amount']:,.0f} may push allocation "
                    f"beyond {int(max_alt*100)}% limit for {client_profile['risk_profile']} profile."
                )

        if flags:
            anomalies.append({
                "date": txn["date"],
                "asset": txn["asset"],
                "type": txn["type"],
                "amount": txn["amount"],
                "flags": flags,
            })

    logger.info(f"[ANOMALY] Detected {len(anomalies)} anomalies")
    return _tool_result(True, data=anomalies)


def anomaly_detect_portfolio_drift(
    portfolio: dict,
    risk_profile: str,
    thresholds: dict,
) -> dict:
    """Check if portfolio allocation has drifted beyond risk profile limits."""
    logger.info(f"[ANOMALY] Checking portfolio drift for {risk_profile} profile")
    drifts = []

    equity_alloc = portfolio.get("equity", 0)
    alt_alloc = portfolio.get("alternative", 0)

    max_equity = thresholds.get("max_equity", 1.0)
    max_alt = thresholds.get("max_alternative", 1.0)

    if equity_alloc > max_equity:
        drifts.append(
            f"Equity allocation {equity_alloc:.0%} exceeds maximum {max_equity:.0%} for {risk_profile} profile."
        )
    if alt_alloc > max_alt:
        drifts.append(
            f"Alternative allocation {alt_alloc:.0%} exceeds maximum {max_alt:.0%} for {risk_profile} profile."
        )

    return _tool_result(True, data=drifts)


# ---------------------------------------------------------------------------
# Reporting Tools
# ---------------------------------------------------------------------------

def reporting_format_insight(
    client: dict,
    anomalies: list,
    portfolio_drifts: list,
    recommendations: str,
) -> dict:
    """Format analysis results into a structured advisory report."""
    report = {
        "report_id": f"RPT-{client['id']}-{datetime.now().strftime('%Y%m%d%H%M%S')}",
        "generated_at": datetime.now().isoformat(),
        "client": {
            "id": client["id"],
            "name": client["name"],
            "risk_profile": client["risk_profile"],
            "portfolio_value": client["portfolio_value"],
        },
        "anomaly_summary": {
            "transaction_anomalies": len(anomalies),
            "portfolio_drift_alerts": len(portfolio_drifts),
            "details": {
                "transactions": anomalies,
                "portfolio": portfolio_drifts,
            },
        },
        "recommendations": recommendations,
        "requires_human_review": len(anomalies) > 0 or len(portfolio_drifts) > 0,
    }
    logger.info(f"[REPORT] Report {report['report_id']} generated")
    return _tool_result(True, data=report)