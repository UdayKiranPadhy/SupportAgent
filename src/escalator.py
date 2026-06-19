"""Escalation decisioning and human-handoff generation.

Decides whether the agent should hand a conversation to a human, based on three
independent triggers, and produces a structured JSON handoff report for the
human responder.
"""
import json

from . import config


def best_score(context_chunks: list) -> float:
    """Highest retrieval (cosine-similarity) score among the chunks, or 0."""
    return max((c.get("score", 0.0) for c in context_chunks), default=0.0)


def keyword_sensitive(text: str) -> bool:
    low = text.lower()
    return any(kw in low for kw in config.SENSITIVE_KEYWORDS)


def should_escalate(user_query: str, classification: dict, context_chunks: list,
                    conv_state: dict = None) -> tuple:
    """Return ``(escalate: bool, reason: str | None)``.

    Triggers, in priority order:
      1. ``sensitive_topic`` — refund/dispute/legal/account-deletion (from the
         classifier's judgement or a keyword match).
      2. ``low_retrieval_confidence`` — best chunk below the threshold, or no
         context retrieved at all.
      3. ``repeated_frustration`` — consecutive frustrated turns at/above limit.
    """
    conv_state = conv_state or {}

    # 1. Sensitive account/billing/legal intent.
    if classification.get("is_sensitive") or keyword_sensitive(user_query):
        return True, "sensitive_topic"

    # 2. Retrieval confidence too low to answer safely.
    if not context_chunks or best_score(context_chunks) < config.CONFIDENCE_THRESHOLD:
        return True, "low_retrieval_confidence"

    # 3. Sustained, unresolved frustration across turns.
    if conv_state.get("consecutive_frustration", 0) >= config.FRUSTRATION_TURN_LIMIT:
        return True, "repeated_frustration"

    return False, None


_ACTION_BY_REASON = {
    "sensitive_topic": (
        "Route to a billing/account specialist. Verify the customer's identity "
        "and review their payment/account records before taking any action."
    ),
    "low_retrieval_confidence": (
        "No confident knowledge-base match was found. A human should review the "
        "question and consider adding/clarifying documentation."
    ),
    "repeated_frustration": (
        "Customer shows sustained frustration across multiple turns. Prioritize a "
        "prompt, empathetic human follow-up."
    ),
}


def generate_handoff_summary(user_query: str, classification: dict,
                             context_chunks: list, reason: str) -> str:
    """Build the structured JSON handoff report passed to the human agent."""
    handoff = {
        "escalation_reason": reason,
        "persona": classification.get("persona"),
        "is_sensitive": bool(classification.get("is_sensitive")),
        "detected_issue": (user_query[:200] + "…") if len(user_query) > 200 else user_query,
        "retrieved_sources": [c.get("source") for c in context_chunks],
        "top_confidence_score": round(best_score(context_chunks), 4),
        "confidence_threshold": config.CONFIDENCE_THRESHOLD,
        "recommended_action": _ACTION_BY_REASON.get(reason, "Human review required."),
    }
    return json.dumps(handoff, indent=2)
