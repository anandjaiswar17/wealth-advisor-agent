# Wealth Advisor Agent System

A lightweight multi-agent system built with **LangGraph** that simulates a Wealth Advisor Assistant. It ingests client financial data, runs anomaly detection, generates LLM-powered advisory recommendations, and produces structured reports — with a human-in-the-loop review checkpoint.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        ORCHESTRATOR                         │
│              (LangGraph StateGraph — orchestrator.py)       │
└──────┬──────────────────────────────────────────────────────┘
       │
       ▼
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│ Data Fetcher │────▶│   Analyzer   │────▶│   Advisor    │
│    Agent     │     │    Agent     │     │    Agent     │
└──────┬───────┘     └──────┬───────┘     └──────┬───────┘
       │                    │                    │
  CRM API tool         Anomaly Detection    Groq LLM (llama-3.3-70b)
  Data API tool        Risk Thresholds      Fallback rules
  LT Memory            Portfolio Drift
       │                                         │
       ▼                                         ▼
┌──────────────────────────────────────────────────────┐
│                 Human Review Checkpoint              │
│           (approve / reject / edit recs)             │
└────────────────────────┬─────────────────────────────┘
                         │ approved
                         ▼
                 ┌───────────────┐
                 │   Reporter    │──▶ JSON Report + Long-Term Memory
                 │    Agent     │
                 └───────────────┘
```

### Agent Interactions

| Agent | Reads from State | Writes to State | Tools Used |
|---|---|---|---|
| **Data Fetcher** | `client_id` | `client_profile`, `transactions`, `portfolio`, `prior_context` | `crm_get_client`, `data_get_transactions`, `data_get_portfolio`, Long-Term Memory |
| **Analyzer** | `client_profile`, `transactions`, `portfolio` | `risk_thresholds`, `transaction_anomalies`, `portfolio_drifts` | `risk_get_thresholds`, `anomaly_detect_transactions`, `anomaly_detect_portfolio_drift` |
| **Advisor** | All analysis fields | `recommendations` | Groq API (`llama-3.3-70b-versatile`) |
| **Human Review** | `transaction_anomalies`, `portfolio_drifts`, `recommendations` | `human_approved`, optionally `recommendations` | stdin (interactive) |
| **Reporter** | All fields | `report` | `reporting_format_insight`, Long-Term Memory |

---

## Key Design Decisions & Trade-offs

### 1. LangGraph as orchestrator, not LangChain agents
LangGraph gives explicit control over the graph topology (nodes, edges, conditional routing) without hiding the execution flow inside opaque agent loops. Each agent is a plain Python function — easy to test, mock, and reason about.

**Trade-off:** More boilerplate than `AgentExecutor`, but far easier to debug and extend.

### 2. Tool abstraction via `tools/tool_registry.py`
All external calls (CRM, market data, anomaly detection) are plain functions with a standard `_tool_result(success, data, error)` return shape. Agents call these functions — never raw API clients. This makes it trivial to swap a mock for a real API without touching agent code.

**Trade-off:** A formal tool registry with dynamic dispatch (like LangChain's `@tool`) would be more extensible, but adds unnecessary complexity for this scope.

### 3. Shared state dict (TypedDict)
LangGraph's `StateGraph` passes a single `AdvisorState` TypedDict between nodes. Each agent reads what it needs and returns a partial update. This is the idiomatic LangGraph pattern and doubles as the short-term memory for the session.

**Trade-off:** A very large state dict could become unwieldy; in production you'd use a Pydantic model for validation.

### 4. Two-tier memory
- **Short-term:** The LangGraph state dict itself — lives for one pipeline run.
- **Long-term:** A JSON file (`logs/long_term_memory.json`) keyed by client ID — persists across runs. In production this would be a vector store or relational DB, but a file removes all infrastructure dependencies for this assignment.

### 5. Human-in-the-Loop as a conditional edge
The HITL node is a standard LangGraph node. It has a companion conditional edge function (`should_proceed_after_review`) that routes to `reporter` (approved) or `END` (rejected). This is intentional — LangGraph's interrupt/resume mechanism is more suitable for async/web deployments; for a CLI demo, a blocking `input()` is clearer and requires no extra setup.

### 6. Graceful LLM fallback
If the Groq API is unavailable (no key, network error), the Advisor Agent falls back to a rule-based summary. The pipeline never crashes — it degrades gracefully.

---

## Assumptions

- Client IDs (`C001`, `C002`, `C003`) are known to the caller. A real system would have a client lookup/search step.
- All financial data (transactions, portfolio, market data) is mock. The tool interface is designed so swapping in real API calls requires changing only `tools/tool_registry.py`.
- Anomaly detection uses rule-based heuristics (volatility mismatch, large transaction thresholds, alternative asset limits). A real system would use statistical or ML-based detection.
- The long-term memory stores only summary metadata (anomaly count, report ID). A production system would embed and store full advisory narratives for semantic retrieval.
- Currency is INR (₹) throughout.

---

## Project Structure

```
wealth-advisor-agent/
├── main.py                    # CLI entry point
├── orchestrator.py            # LangGraph graph definition + run_pipeline()
├── logger_config.py           # Logging setup (console + rotating file)
├── requirements.txt
│
├── agents/
│   ├── state.py               # AdvisorState TypedDict (shared graph state)
│   ├── data_fetcher.py        # Data Fetcher Agent node
│   ├── analyzer.py            # Analyzer Agent node
│   ├── advisor.py             # Advisor Agent node (LLM-powered)
│   ├── hitl.py                # Human-in-the-Loop checkpoint + routing
│   └── reporter.py            # Reporter Agent node
│
├── tools/
│   └── tool_registry.py       # All tool functions (CRM, data, anomaly, report)
│
├── memory/
│   └── memory.py              # ShortTermMemory + LongTermMemory classes
│
├── data/
│   └── mock_data.py           # Mock clients, transactions, portfolio, market data
│
└── logs/                      # Auto-created at runtime
    ├── advisor_YYYYMMDD.log   # Rotating log file
    ├── long_term_memory.json  # Persisted client history
    └── RPT-*.json             # Generated advisory reports
```

---

## Setup & Run

### Prerequisites
- Python 3.11+
- A Groq API key — free at https://console.groq.com (for LLM recommendations; falls back gracefully without one)

### Install

```bash
git clone <repo-url>
cd wealth-advisor-agent
pip install -r requirements.txt
```

### Configure API Key

```bash
export GROQ_API_KEY=gsk_...
```

Without a key, the Advisor Agent uses a rule-based fallback — all other agents work normally.

### Run

```bash
# Interactive — pick a client from the menu
python main.py

# Specific client, with human review (interactive HITL)
python main.py --client C001

# Specific client, auto-approve (headless/CI mode)
python main.py --client C001 --auto

# All clients in batch mode
python main.py --all --auto
```

---

## Sample Output

```
======================================================================
  WEALTH ADVISORY REPORT — RPT-C001-20250513143201
======================================================================
  Client      : Anand Jaiswar (C001)
  Risk Profile: Moderate
  Portfolio   : ₹1,250,000
  Generated   : 2025-05-13T14:32:01

📊 ANOMALY SUMMARY
   Transaction Anomalies : 3
   Portfolio Drift Alerts: 0

   ⚑ Transaction Flags:
     [2025-04-10] US Tech Fund — ₹200,000
       → Asset 'US Tech Fund' has volatility 'high', not suitable for moderate profile.
     [2025-04-20] HDFC Bank — ₹850,000
       → Large transaction of ₹850,000 exceeds threshold of ₹500,000.
     [2025-04-22] Crypto Fund — ₹400,000
       → Asset 'Crypto Fund' has volatility 'very_high', not suitable for moderate profile.

📝 RECOMMENDATIONS

1. Executive Summary
   Anand Jaiswar's portfolio shows concerning risk misalignment. Three recent
   transactions violated her moderate risk profile ...

[... LLM-generated advisory text ...]
```

---