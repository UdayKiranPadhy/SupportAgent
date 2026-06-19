"""Central configuration — the single source of truth for models, RAG and
escalation thresholds, storage paths, and the mock/live switch.

Everything here is overridable via environment variables (loaded from ``.env``)
so the same code runs locally, in CI, and on Streamlit Community Cloud.
"""
import os

from dotenv import load_dotenv

load_dotenv()  # populate os.environ from a local .env if present


def _get_api_key() -> str:
    """Read the Gemini API key from the environment, falling back to Streamlit
    secrets when deployed (e.g. Community Cloud sets ``st.secrets``)."""
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if key:
        return key
    try:  # st.secrets only resolves inside a running Streamlit app
        import streamlit as st

        return str(st.secrets.get("GEMINI_API_KEY", "")).strip()
    except Exception:
        return ""


GEMINI_API_KEY = _get_api_key()

# Mock mode swaps in deterministic stand-ins for every Gemini call, so the app
# runs with no key (offline demos / CI / grading) and never burns quota. It is
# forced on when no key is configured, or explicitly via USE_MOCK=true.
_force_mock = os.environ.get("USE_MOCK", "").strip().lower() in ("1", "true", "yes")
USE_MOCK = _force_mock or not GEMINI_API_KEY

# --- Models (configurable) ------------------------------------------------
# The reference doc used 'gemini-2.5-flash-preview-09-2025'; we default to the
# stable GA model the preview alias now resolves to.
GENERATION_MODEL = os.environ.get("GENERATION_MODEL", "gemini-2.5-flash")
# The reference doc named 'text-embedding-004', but it has been retired from the
# Gemini API; 'gemini-embedding-001' is the current GA embedding model.
EMBEDDING_MODEL = os.environ.get("EMBEDDING_MODEL", "gemini-embedding-001")
EMBEDDING_DIM = 768  # dimensionality used by the MOCK embedder only

# --- RAG parameters -------------------------------------------------------
CHUNK_SIZE = int(os.environ.get("CHUNK_SIZE", "500"))
CHUNK_OVERLAP = int(os.environ.get("CHUNK_OVERLAP", "50"))
TOP_K = int(os.environ.get("TOP_K", "3"))

# --- Escalation -----------------------------------------------------------
# Minimum cosine similarity of the best retrieved chunk; below this we hand off.
CONFIDENCE_THRESHOLD = float(os.environ.get("CONFIDENCE_THRESHOLD", "0.45"))
# Consecutive "Frustrated User" turns that trigger a human handoff.
FRUSTRATION_TURN_LIMIT = int(os.environ.get("FRUSTRATION_TURN_LIMIT", "2"))

# Sensitive intents that escalate regardless of retrieval confidence.
# NOTE: intentionally narrower than the word "billing" — a high-level question
# about billing *timelines* (test scenario 3) must NOT escalate, while a refund
# demand / disputed charge on one's own account (test scenario 5) must. The live
# classifier also returns an `is_sensitive` judgement that complements this list.
SENSITIVE_KEYWORDS = [
    "refund", "chargeback", "charge back", "duplicate charge", "duplicate charges",
    "double charged", "double charge", "overcharged", "over charged",
    "unauthorized charge", "unauthorised charge", "wrong charge", "incorrect charge",
    "cancel my account", "close my account", "delete my account",
    "deactivate my account", "terminate my account",
    "lawsuit", "legal action", "take legal", "sue you", "attorney", "lawyer",
    "gdpr deletion", "data deletion request", "right to be forgotten",
]

# --- Storage --------------------------------------------------------------
CHROMA_DIR = os.environ.get("CHROMA_DIR", "./chroma_db")
DATA_DIR = os.environ.get("DATA_DIR", "./data")
COLLECTION_NAME = "support_kb"

# --- Personas -------------------------------------------------------------
PERSONAS = ["Technical Expert", "Frustrated User", "Business Executive"]
