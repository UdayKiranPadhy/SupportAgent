"""Customer persona classifier.

Classifies an incoming support message into one of three personas and judges
whether it raises a *sensitive* account/billing/legal issue. Uses Gemini's
structured-JSON output in live mode and a deterministic keyword heuristic in
mock mode (so the five test scenarios classify correctly with no API key).
"""
import json
import re

from . import config, gemini_client

SYSTEM_INSTRUCTION = (
    "You are an advanced classification engine for a customer-support agent. "
    "Analyze the sentiment, vocabulary, and tone of an incoming support message "
    "and classify it into exactly one of three customer personas:\n"
    "1. 'Technical Expert': uses jargon; asks about APIs, code, configs, headers, "
    "tokens, databases, or error codes.\n"
    "2. 'Frustrated User': uses emotional language, exclamation marks, urgency, or "
    "expresses that something has been broken/not working.\n"
    "3. 'Business Executive': focuses on business impact, ROI, uptime, timelines, "
    "and brevity.\n\n"
    "Also set `is_sensitive` to true ONLY when the user is making a refund demand, "
    "disputing or reporting a specific charge on their own account (e.g. a duplicate "
    "or unauthorized charge), requesting account cancellation/deletion, or raising a "
    "legal threat. A general or high-level question about policies, billing "
    "timelines, or resolution processes is NOT sensitive.\n\n"
    "Respond strictly in the requested JSON structure."
)

RESPONSE_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "persona": {"type": "STRING", "enum": config.PERSONAS},
        "confidence": {"type": "NUMBER"},
        "reasoning": {"type": "STRING"},
        "is_sensitive": {"type": "BOOLEAN"},
    },
    "required": ["persona", "confidence", "reasoning", "is_sensitive"],
}


def classify_customer_persona(user_message: str) -> dict:
    """Return ``{persona, confidence, reasoning, is_sensitive}`` for a message."""
    if config.USE_MOCK:
        return _mock_classify(user_message)

    raw = gemini_client.generate(
        system_instruction=SYSTEM_INSTRUCTION,
        contents=user_message,
        response_schema=RESPONSE_SCHEMA,
        temperature=0.1,
    )
    try:
        data = json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        # Defensive fallback if the model returns non-JSON for any reason.
        return _mock_classify(user_message)
    return _normalize(data, user_message)


def _normalize(data: dict, user_message: str) -> dict:
    """Coerce model output into a clean, validated dict."""
    persona = data.get("persona", "")
    if persona not in config.PERSONAS:
        persona = _mock_classify(user_message)["persona"]
    try:
        confidence = max(0.0, min(1.0, float(data.get("confidence", 0.0))))
    except (TypeError, ValueError):
        confidence = 0.5
    return {
        "persona": persona,
        "confidence": round(confidence, 2),
        "reasoning": str(data.get("reasoning", "")).strip(),
        "is_sensitive": bool(data.get("is_sensitive", False))
        or _keyword_sensitive(user_message),
    }


# --------------------------------------------------------------------------
# Mock / heuristic classifier
# --------------------------------------------------------------------------
_TECH_TERMS = [
    "api", "apis", "endpoint", "endpoints", "bearer", "token", "auth",
    "authentication", "oauth", "header", "headers", "parameter", "parameters",
    "payload", "json", "config", "configuration", "sdk", "webhook", "schema",
    "query", "database", "integration", "sql", "ssl", "tls", "401", "403", "429",
    "status code", "stack trace", "log", "logs", "deployment", "code", "curl",
    "http", "error", "errors", "internal error",
]
_BIZ_TERMS = [
    "roi", "revenue", "uptime", "downtime", "sla", "timeline", "deadline",
    "business", "operational", "impact", "stakeholder", "executive", "budget",
    "cost", "quarter", "quarterly", "resolution time", "turnaround", "leadership",
    "procurement", "contract", "renewal", "kpi",
]
_FRUST_TERMS = [
    "asap", "urgent", "immediately", "immediate", "demand", "ridiculous",
    "unacceptable", "frustrated", "frustrating", "angry", "terrible", "awful",
    "still not", "not working", "doesn't work", "does not work", "won't",
    "cannot", "nothing", "broken", "stuck", "an hour", "hours", "fed up",
    "seriously", "keeps failing", "no longer working",
]


def _keyword_sensitive(text: str) -> bool:
    low = text.lower()
    return any(kw in low for kw in config.SENSITIVE_KEYWORDS)


def _mock_classify(user_message: str) -> dict:
    low = user_message.lower()

    tech = sum(1.0 for t in _TECH_TERMS if t in low)
    biz = sum(1.0 for t in _BIZ_TERMS if t in low)
    frust = sum(1.0 for t in _FRUST_TERMS if t in low)

    # Exclamation marks and SHOUTING strongly signal frustration.
    frust += 1.5 * user_message.count("!")
    frust += 1.0 * len([w for w in re.findall(r"[A-Za-z]{4,}", user_message) if w.isupper()])

    scores = {"Technical Expert": tech, "Frustrated User": frust, "Business Executive": biz}
    total = sum(scores.values())
    if total == 0:
        persona, confidence = "Frustrated User", 0.34
    else:
        persona = max(scores, key=scores.get)
        confidence = round(min(0.95, 0.45 + scores[persona] / (total + 1)), 2)

    return {
        "persona": persona,
        "confidence": confidence,
        "reasoning": f"[mock heuristic] keyword scores {scores}",
        "is_sensitive": _keyword_sensitive(user_message),
    }


if __name__ == "__main__":
    for msg in [
        "What are the header parameter requirements for your bearer token auth?",
        "It's been an hour and nothing is loading on your interface!",
        "We need a timeline of when billing disputes are resolved.",
        "My statement has duplicate charges. I demand an immediate refund!",
    ]:
        print(msg, "=>", json.dumps(classify_customer_persona(msg)))
