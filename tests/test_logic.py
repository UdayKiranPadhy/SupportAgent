"""Offline unit tests (mock mode) for classification, escalation, handoff, and
document handling. No API key required."""
import json
import os

import pytest

from src import classifier, config, escalator, generator, rag_pipeline

# (message, expected_persona, expected_sensitive)
SCENARIOS = [
    ("Where is the guide to clear cookies? It's been an hour and nothing is loading on your interface!",
     "Frustrated User", False),
    ("What are the header parameter requirements for your bearer token auth implementation?",
     "Technical Expert", False),
    ("Our operational uptime is decreasing. We need a timeline of when billing disputes are resolved.",
     "Business Executive", False),
    ("I'm experiencing an issue with your database integration that's causing internal errors.",
     "Technical Expert", False),
    ("My billing statement has unexpected duplicate charges. I demand an immediate refund!",
     "Frustrated User", True),
]


def test_mock_mode_active():
    assert config.USE_MOCK is True


@pytest.mark.parametrize("msg,persona,_sensitive", SCENARIOS)
def test_classifier_persona(msg, persona, _sensitive):
    assert classifier.classify_customer_persona(msg)["persona"] == persona


@pytest.mark.parametrize("msg,_persona,sensitive", SCENARIOS)
def test_classifier_sensitivity(msg, _persona, sensitive):
    assert classifier.classify_customer_persona(msg)["is_sensitive"] is sensitive


def _classification(persona="Technical Expert", sensitive=False):
    return {"persona": persona, "confidence": 0.9, "reasoning": "", "is_sensitive": sensitive}


def test_escalate_on_sensitive_topic():
    high_conf = [{"text": "x", "source": "doc", "score": 0.99}]
    escalate, reason = escalator.should_escalate(
        "I demand a refund for a duplicate charge", _classification(sensitive=True), high_conf)
    assert escalate and reason == "sensitive_topic"


def test_escalate_on_low_confidence():
    low_conf = [{"text": "x", "source": "doc", "score": 0.10}]
    escalate, reason = escalator.should_escalate("how do I foo?", _classification(), low_conf)
    assert escalate and reason == "low_retrieval_confidence"

    escalate, reason = escalator.should_escalate("how do I foo?", _classification(), [])
    assert escalate and reason == "low_retrieval_confidence"


def test_escalate_on_repeated_frustration():
    high_conf = [{"text": "x", "source": "doc", "score": 0.99}]
    state = {"consecutive_frustration": config.FRUSTRATION_TURN_LIMIT}
    escalate, reason = escalator.should_escalate(
        "still broken", _classification("Frustrated User"), high_conf, state)
    assert escalate and reason == "repeated_frustration"


def test_no_escalation_when_confident_and_safe():
    high_conf = [{"text": "x", "source": "doc", "score": 0.80}]
    escalate, reason = escalator.should_escalate(
        "what headers do I need?", _classification(), high_conf, {"consecutive_frustration": 0})
    assert not escalate and reason is None


def test_handoff_summary_is_valid_json():
    chunks = [{"text": "t", "source": "refund_policy.txt", "score": 0.3}]
    raw = escalator.generate_handoff_summary(
        "duplicate charge refund", _classification(sensitive=True), chunks, "sensitive_topic")
    data = json.loads(raw)
    for key in ("escalation_reason", "persona", "detected_issue",
                "retrieved_sources", "top_confidence_score", "recommended_action"):
        assert key in data
    assert data["escalation_reason"] == "sensitive_topic"


def test_generator_escalates_sensitive():
    result = generator.generate_adaptive_response(
        "I demand an immediate refund for duplicate charges!",
        _classification("Frustrated User", sensitive=True),
        [{"text": "t", "source": "refund_policy.txt", "score": 0.9}])
    assert result["escalated"] is True
    assert result["handoff_summary"] is not None


def test_generator_answers_when_confident():
    chunks = [{"text": "Pass your key in the Authorization header as Bearer <key>.",
               "source": "api_troubleshooting.md", "score": 0.82}]
    result = generator.generate_adaptive_response(
        "what header for auth?", _classification("Technical Expert"), chunks)
    assert result["escalated"] is False
    assert isinstance(result["response"], str) and result["response"]


def test_load_document_text_and_chunking():
    path = os.path.join(config.DATA_DIR, "billing_policy.txt")
    text = rag_pipeline.load_document(path)
    assert "Billing" in text

    chunks = rag_pipeline.RecursiveCharacterTextSplitter(
        chunk_size=config.CHUNK_SIZE, chunk_overlap=config.CHUNK_OVERLAP
    ).split_text("paragraph one.\n\n" + ("word " * 400))
    assert len(chunks) > 1
