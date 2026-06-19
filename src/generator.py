"""Persona-adaptive response generator.

Combines the user query, the classified persona, and the retrieved context into
a grounded, tone-matched answer — or, when the escalation check fires, returns a
human-handoff package instead.
"""
from . import config, escalator, gemini_client

# Per-persona system-prompt instruction sets.
PERSONA_INSTRUCTIONS = {
    "Technical Expert": (
        "You are a Senior Systems Engineer. Provide clear root-cause analysis, "
        "configuration specifications, and precise API pathways or code blocks. "
        "Keep technical descriptions exact and well structured."
    ),
    "Frustrated User": (
        "You are a deeply empathetic, reassuring Customer Care Specialist. Begin "
        "with a warm, genuine validation of their difficulty. Then give simple, "
        "reassuring, action-oriented bullet steps. Avoid confusing jargon."
    ),
    "Business Executive": (
        "You are a concise Client Relations Director. Focus on direct business "
        "outcomes, impact summaries, and timelines for resolution. Keep responses "
        "brief and professional; skip unnecessary configuration detail."
    ),
}

# Friendly escalation messages, tailored to why we're handing off.
_ESCALATION_MESSAGE = {
    "sensitive_topic": (
        "This involves your account and billing details, so I'm connecting you "
        "with a human specialist who can securely review your account and help "
        "directly. They'll have the full context of your request."
    ),
    "low_retrieval_confidence": (
        "I want to make sure you get an accurate answer, and I couldn't find a "
        "confident match in our documentation for this. I'm connecting you with a "
        "human support specialist who can help."
    ),
    "repeated_frustration": (
        "I'm sorry this has been frustrating and that we haven't resolved it yet. "
        "I'm escalating you to a human specialist who can give this the attention "
        "it deserves."
    ),
}


def _build_system_prompt(persona: str, context_chunks: list) -> str:
    persona_instructions = PERSONA_INSTRUCTIONS.get(
        persona, PERSONA_INSTRUCTIONS["Frustrated User"]
    )
    context_text = "\n\n".join(
        f"Source [{c['source']}]: {c['text']}" for c in context_chunks
    )
    return (
        f"{persona_instructions}\n\n"
        "CRITICAL RULES:\n"
        "- Base your response ONLY on the provided context documents.\n"
        "- Do not invent facts, URLs, endpoints, or steps not present in the context.\n"
        "- If the context does not contain the answer, say so plainly.\n\n"
        f"FACTUAL CONTEXT DOCUMENTS:\n{context_text}"
    )


def generate_adaptive_response(user_query: str, classification: dict,
                               context_chunks: list, conv_state: dict = None) -> dict:
    """Produce the agent's reply.

    Returns a dict: ``escalated`` (bool), ``escalation_reason``, ``persona``,
    ``response`` (text shown to the user), and ``handoff_summary`` (JSON string
    when escalated, else ``None``).
    """
    persona = classification.get("persona", "Frustrated User")

    escalate, reason = escalator.should_escalate(
        user_query, classification, context_chunks, conv_state
    )
    if escalate:
        return {
            "escalated": True,
            "escalation_reason": reason,
            "persona": persona,
            "response": _ESCALATION_MESSAGE.get(
                reason, _ESCALATION_MESSAGE["low_retrieval_confidence"]
            ),
            "handoff_summary": escalator.generate_handoff_summary(
                user_query, classification, context_chunks, reason
            ),
        }

    system_prompt = _build_system_prompt(persona, context_chunks)
    response_text = gemini_client.generate(
        system_instruction=system_prompt,
        contents=user_query,
        temperature=0.2,
    )
    return {
        "escalated": False,
        "escalation_reason": None,
        "persona": persona,
        "response": response_text,
        "handoff_summary": None,
    }
