"""Shared Gemini access layer.

One lazily-created client, thin ``embed_text`` / ``generate`` helpers, an
exponential-backoff retry wrapper (the assignment's recommended optimization for
rate limits), and a deterministic MOCK fallback so the whole app runs with no
API key.
"""
import hashlib
import json
import random
import re
import time

import numpy as np

from . import config

_client = None  # real google-genai client, created on first live call


def _get_client():
    global _client
    if _client is None:
        from google import genai

        _client = genai.Client(api_key=config.GEMINI_API_KEY)
    return _client


def _non_retryable(exc) -> bool:
    """Client errors other than rate-limiting (e.g. 400/401/403/404) won't
    succeed on retry, so fail fast instead of burning the backoff budget."""
    code = getattr(exc, "code", None) or getattr(exc, "status_code", None)
    return code in (400, 401, 403, 404)


def call_with_backoff(func, *args, max_retries: int = 5, **kwargs):
    """Retry ``func`` with exponential backoff + jitter to ride out API rate
    limits. Re-raises immediately on non-transient client errors, and re-raises
    the last error if all attempts fail."""
    for attempt in range(max_retries):
        try:
            return func(*args, **kwargs)
        except Exception as exc:
            if _non_retryable(exc) or attempt == max_retries - 1:
                raise
            time.sleep((2 ** attempt) + random.uniform(0, 1))


# --------------------------------------------------------------------------
# Embeddings
# --------------------------------------------------------------------------
def embed_text(text: str, task_type: str = "RETRIEVAL_DOCUMENT") -> list:
    """Return an embedding vector for ``text``.

    ``task_type`` should be ``RETRIEVAL_DOCUMENT`` when indexing chunks and
    ``RETRIEVAL_QUERY`` when embedding a user query — this asymmetric hinting
    measurably improves retrieval quality with Gemini embeddings.
    """
    if config.USE_MOCK:
        return _mock_embed(text)

    from google.genai import types

    def _do():
        resp = _get_client().models.embed_content(
            model=config.EMBEDDING_MODEL,
            contents=text,
            config=types.EmbedContentConfig(task_type=task_type),
        )
        return list(resp.embeddings[0].values)

    return call_with_backoff(_do)


def _mock_embed(text: str) -> list:
    """Deterministic bag-of-hashed-tokens embedding. Texts that share words land
    closer under cosine similarity, so retrieval is still meaningful offline."""
    dim = config.EMBEDDING_DIM
    vec = np.zeros(dim, dtype=np.float32)
    for tok in re.findall(r"[a-z0-9]+", text.lower()):
        h = int(hashlib.md5(tok.encode()).hexdigest(), 16)
        vec[h % dim] += 1.0
        vec[(h // dim) % dim] += 0.5  # a second slot reduces hash collisions
    norm = np.linalg.norm(vec)
    if norm > 0:
        vec /= norm
    return vec.tolist()


# --------------------------------------------------------------------------
# Generation
# --------------------------------------------------------------------------
def generate(system_instruction: str, contents: str, response_schema=None,
             temperature: float = 0.2) -> str:
    """Generate model output as a string. When ``response_schema`` is provided,
    the model is constrained to JSON matching that schema."""
    if config.USE_MOCK:
        return _mock_generate(system_instruction, contents, response_schema)

    from google.genai import types

    cfg_kwargs = dict(system_instruction=system_instruction, temperature=temperature)
    if response_schema is not None:
        cfg_kwargs["response_mime_type"] = "application/json"
        cfg_kwargs["response_schema"] = response_schema

    def _do():
        resp = _get_client().models.generate_content(
            model=config.GENERATION_MODEL,
            contents=contents,
            config=types.GenerateContentConfig(**cfg_kwargs),
        )
        return resp.text

    return call_with_backoff(_do)


def _mock_generate(system_instruction: str, contents: str, response_schema) -> str:
    """Offline stand-in. Classification is mocked in classifier.py, so a schema
    here is only a safety net; freeform generation echoes the grounded context
    so the UI still shows a sensible, source-based answer."""
    if response_schema is not None:
        return json.dumps(
            {"persona": "Frustrated User", "confidence": 0.5,
             "reasoning": "[mock] structured fallback", "is_sensitive": False}
        )

    snippet = ""
    m = re.search(r"FACTUAL CONTEXT DOCUMENTS:\n(.+)", system_instruction, re.S)
    if m:
        snippet = m.group(1).strip().split("\n\n")[0][:400]
    return (
        "[MOCK MODE — no live Gemini call] Based on our documentation:\n\n"
        f"{snippet}\n\n"
        "_Set GEMINI_API_KEY in .env to generate a real persona-adaptive answer._"
    )
