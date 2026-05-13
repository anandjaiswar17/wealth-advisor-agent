"""
Memory Layer

Short-term memory: session context (in-memory dict, lives per run).
Long-term memory:  persisted JSON file of historical insights per client.
"""

import json
import logging
import os
from datetime import datetime
from typing import Any

logger = logging.getLogger("wealth_advisor.memory")

LONG_TERM_STORE_PATH = os.path.join(os.path.dirname(__file__), "..", "logs", "long_term_memory.json")


# ---------------------------------------------------------------------------
# Short-Term Memory  (per-session, lives in LangGraph state)
# ---------------------------------------------------------------------------

class ShortTermMemory:
    """
    Thin wrapper around a dict used as the session scratchpad.
    The LangGraph state dict IS the short-term memory; this class
    provides typed helpers for clarity.
    """

    @staticmethod
    def get(state: dict, key: str, default: Any = None) -> Any:
        return state.get("memory", {}).get(key, default)

    @staticmethod
    def set(state: dict, key: str, value: Any) -> dict:
        memory = state.get("memory", {})
        memory[key] = value
        return {**state, "memory": memory}


# ---------------------------------------------------------------------------
# Long-Term Memory  (JSON file, persists across runs)
# ---------------------------------------------------------------------------

class LongTermMemory:
    """
    Stores per-client historical summaries in a local JSON file.
    In production this would be a vector DB or a relational store.
    """

    def __init__(self, path: str = LONG_TERM_STORE_PATH):
        self.path = path
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        if not os.path.exists(self.path):
            self._write({})

    def _read(self) -> dict:
        try:
            with open(self.path) as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            return {}

    def _write(self, data: dict) -> None:
        with open(self.path, "w") as f:
            json.dump(data, f, indent=2)

    def get_history(self, client_id: str) -> list[dict]:
        """Return past insights for a client."""
        store = self._read()
        history = store.get(client_id, [])
        logger.info(f"[MEMORY] Retrieved {len(history)} historical records for {client_id}")
        return history

    def save_insight(self, client_id: str, insight: dict) -> None:
        """Append a new insight to the client's history."""
        store = self._read()
        history = store.get(client_id, [])
        history.append({
            "saved_at": datetime.now().isoformat(),
            **insight,
        })
        # Keep only last 10 entries to avoid bloat
        store[client_id] = history[-10:]
        self._write(store)
        logger.info(f"[MEMORY] Saved insight for {client_id}. Total records: {len(store[client_id])}")

    def get_summary_for_context(self, client_id: str) -> str:
        """Return a compact text summary of prior sessions for LLM context."""
        history = self.get_history(client_id)
        if not history:
            return "No prior advisory sessions found for this client."
        lines = [f"Prior sessions ({len(history)} records):"]
        for entry in history[-3:]:  # last 3 sessions
            lines.append(
                f"  • [{entry.get('saved_at', 'unknown')}] "
                f"Anomalies: {entry.get('anomaly_count', 0)}, "
                f"Drift alerts: {entry.get('drift_count', 0)}"
            )
        return "\n".join(lines)


# Singleton instances
long_term_memory = LongTermMemory()