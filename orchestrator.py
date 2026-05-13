"""
Orchestrator — LangGraph Graph Definition

Wires all agents into a directed graph and exposes a clean run() interface.

Graph flow:
    data_fetcher → analyzer → advisor → human_review → reporter
                                                      ↘ (rejected) → END
"""

import logging
import sys

from langgraph.graph import END, StateGraph

from agents.analyzer import analyzer_agent
from agents.advisor import advisor_agent
from agents.data_fetcher import data_fetcher_agent
from agents.hitl import human_review_checkpoint, should_proceed_after_review
from agents.reporter import reporter_agent
from agents.state import AdvisorState

logger = logging.getLogger("wealth_advisor.orchestrator")


def _check_for_error(state: AdvisorState) -> str:
    """Conditional edge: abort graph if a fatal error occurred."""
    if state.get("error"):
        logger.error(f"[Orchestrator] Fatal error — aborting: {state['error']}")
        return "end"
    return "continue"


def build_graph() -> StateGraph:
    """Construct and compile the LangGraph agent graph."""
    graph = StateGraph(AdvisorState)

    # --- Register nodes ---
    graph.add_node("data_fetcher",    data_fetcher_agent)
    graph.add_node("analyzer",        analyzer_agent)
    graph.add_node("advisor",         advisor_agent)
    graph.add_node("human_review",    human_review_checkpoint)
    graph.add_node("reporter",        reporter_agent)

    # --- Entry point ---
    graph.set_entry_point("data_fetcher")

    # data_fetcher → (error check) → analyzer
    graph.add_conditional_edges(
        "data_fetcher",
        _check_for_error,
        {"continue": "analyzer", "end": END},
    )

    # analyzer → advisor (always proceed; partial failures are non-fatal)
    graph.add_edge("analyzer", "advisor")

    # advisor → human_review
    graph.add_edge("advisor", "human_review")

    # human_review → reporter OR end
    graph.add_conditional_edges(
        "human_review",
        should_proceed_after_review,
        {"reporter": "reporter", "end": END},
    )

    # reporter → END
    graph.add_edge("reporter", END)

    return graph.compile()


def run_pipeline(
    client_id: str,
    skip_human_review: bool = False,
) -> AdvisorState:
    """
    Entry point: run the full wealth advisory pipeline for a client.

    Args:
        client_id:         Client identifier (e.g. 'C001').
        skip_human_review: If True, bypasses the HITL checkpoint (useful for batch/CI).

    Returns:
        Final AdvisorState with report, recommendations, and any errors.
    """
    logger.info(f"[Orchestrator] Starting pipeline for client: {client_id}")

    app = build_graph()

    initial_state: AdvisorState = {
        "client_id": client_id,
        "skip_human_review": skip_human_review,
        "memory": {},
    }

    final_state = app.invoke(initial_state)
    logger.info("[Orchestrator] Pipeline complete.")
    return final_state