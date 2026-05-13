"""
Advisor Agent

Responsibility: Use the Groq API (llama-3.3-70b) to generate structured,
actionable wealth advisory recommendations based on analysis results.
Writes to state: recommendations.
"""

import json
import logging
import os

from groq import Groq

from agents.state import AdvisorState

logger = logging.getLogger("wealth_advisor.agent.advisor")



SYSTEM_PROMPT = """You are a senior wealth advisor with 20+ years of experience.
You receive structured financial data about a client and produce a concise,
actionable advisory report in plain English.

Format your response with these sections:
1. Executive Summary (2-3 sentences)
2. Key Risk Findings (bullet points)
3. Actionable Recommendations (numbered list, specific and concrete)
4. Priority Actions (top 2-3 immediate steps)

Be direct, specific, and avoid generic financial platitudes.
Mention specific assets and amounts where relevant.
Keep the entire response under 400 words."""


def advisor_agent(state: AdvisorState) -> AdvisorState:
    """
    LangGraph node: Advisor Agent.

    Builds a rich context prompt and calls Groq (llama-3.3-70b) to generate
    advisory text. Falls back gracefully if the API is unavailable.
    """
    client_profile = state.get("client_profile", {})
    transactions = state.get("transactions", [])
    portfolio = state.get("portfolio", {})
    anomalies = state.get("transaction_anomalies", [])
    drifts = state.get("portfolio_drifts", [])
    prior_context = state.get("prior_context", "")

    logger.info(f"[Advisor] Generating recommendations for {client_profile.get('name')}")

    prompt = f"""
CLIENT PROFILE:
{json.dumps(client_profile, indent=2)}

CURRENT PORTFOLIO ALLOCATION:
{json.dumps(portfolio, indent=2)}

RECENT TRANSACTIONS (last {len(transactions)} records):
{json.dumps(transactions, indent=2)}

ANOMALIES DETECTED ({len(anomalies)} transaction flags):
{json.dumps(anomalies, indent=2)}

PORTFOLIO DRIFT ALERTS ({len(drifts)} issues):
{json.dumps(drifts, indent=2)}

HISTORICAL CONTEXT:
{prior_context}

Based on the above, provide a structured wealth advisory report.
""".strip()

    try:
        client = Groq()  # raises if GROQ_API_KEY not set
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            max_tokens=600,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
        )
        recommendations = response.choices[0].message.content
        logger.info("[Advisor] Recommendations generated successfully.")
    except Exception as exc:
        logger.error(f"[Advisor] Groq API error: {exc}")
        recommendations = _fallback_recommendations(anomalies, drifts, client_profile)

    return {**state, "recommendations": recommendations}


def _fallback_recommendations(anomalies: list, drifts: list, profile: dict) -> str:
    """Rule-based fallback if the Groq API call fails."""
    lines = [
        "## Advisory Summary (Fallback Mode — LLM unavailable)\n",
        f"Client: {profile.get('name')} | Risk Profile: {profile.get('risk_profile')}",
        "",
        "**Key Risk Findings:**",
    ]
    if anomalies:
        for a in anomalies:
            lines.append(f"  • [{a['date']}] {a['asset']}: {'; '.join(a['flags'])}")
    else:
        lines.append("  • No transaction anomalies detected.")
    if drifts:
        lines.append("\n**Portfolio Drift:**")
        for d in drifts:
            lines.append(f"  • {d}")
    lines.append("\n**Recommendations:**")
    lines.append("  1. Review flagged transactions with the client at the earliest.")
    lines.append("  2. Rebalance portfolio to align with stated risk profile.")
    lines.append("  3. Schedule a follow-up advisory session within 30 days.")
    return "\n".join(lines)