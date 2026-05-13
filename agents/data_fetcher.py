"""
Data Fetcher Agent

Responsibility: Retrieve all required data for a client from CRM and financial
data sources. Writes to state: client_profile, transactions, portfolio, prior_context.
"""

import logging

from agents.state import AdvisorState
from memory.memory import long_term_memory
from tools.tool_registry import (
    crm_get_client,
    data_get_transactions,
    data_get_portfolio,
)

logger = logging.getLogger("wealth_advisor.agent.data_fetcher")


def data_fetcher_agent(state: AdvisorState) -> AdvisorState:
    """
    LangGraph node: Data Fetcher Agent.

    Fetches client profile, transaction history, and portfolio holdings.
    Also loads long-term memory context for richer downstream analysis.
    """
    client_id = state.get("client_id")
    if not client_id:
        logger.error("[DataFetcher] No client_id provided in state.")
        return {**state, "error": "client_id is required to start the pipeline."}

    logger.info(f"[DataFetcher] Starting data fetch for client: {client_id}")
    updates: dict = {}

    # --- 1. CRM: Client profile ---
    crm_result = crm_get_client(client_id)
    if not crm_result["success"]:
        logger.error(f"[DataFetcher] CRM error: {crm_result['error']}")
        return {**state, "error": crm_result["error"]}
    updates["client_profile"] = crm_result["data"]

    # --- 2. Transaction history ---
    txn_result = data_get_transactions(client_id)
    if not txn_result["success"]:
        logger.warning(f"[DataFetcher] No transactions — proceeding with empty list. {txn_result['error']}")
        updates["transactions"] = []
    else:
        updates["transactions"] = txn_result["data"]

    # --- 3. Portfolio holdings ---
    port_result = data_get_portfolio(client_id)
    if not port_result["success"]:
        logger.warning(f"[DataFetcher] No portfolio data — proceeding with empty dict. {port_result['error']}")
        updates["portfolio"] = {}
    else:
        updates["portfolio"] = port_result["data"]

    # --- 4. Long-term memory context ---
    updates["prior_context"] = long_term_memory.get_summary_for_context(client_id)
    logger.info(f"[DataFetcher] Prior context: {updates['prior_context'][:80]}...")

    logger.info(
        f"[DataFetcher] Completed. "
        f"Client: {updates['client_profile']['name']} | "
        f"Transactions: {len(updates['transactions'])} | "
        f"Portfolio assets: {len(updates['portfolio'])}"
    )
    return {**state, **updates}