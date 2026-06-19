# 🎧 Persona-Adaptive Customer Support Agent

An intelligent customer-support agent that **adapts its tone to the customer's
communication persona**, answers **strictly from a grounded knowledge base**
(Retrieval-Augmented Generation), and **escalates to a human** with a structured
handoff report when it cannot safely resolve a request.

Built with **Google Gemini** (generation + embeddings), **ChromaDB** (local
vector store), **LangChain** (chunking), and a **Streamlit** chat UI.

> Runs out of the box with **no API key** in an offline *mock mode*, and with a
> Gemini key in full *live mode*.

---

## Architecture

```
[User Message] ──> [Persona Classifier] ──> {Technical Expert | Frustrated User | Business Executive}
                        │
                        ▼
                [Vector Database] ──> [Cosine Similarity Search] ──> [Top-K Chunks]
                        │
                        ▼
            [Adaptive Prompt Engine] ──> (Retrieval / Sensitivity / Frustration Check)
                        │                                  │
                        │ (confident & safe)               │ (low confidence / sensitive / repeated frustration)
                        ▼                                  ▼
             [Generate Adaptive Response]          [Escalate to Human Agent]
                                                           │
                                                           ▼
                                                  [Generate Handoff JSON]
```

Each user turn flows: **classify → retrieve → check escalation → respond _or_ hand off.**

---

## Features

- **Persona classification** — every message is classified as *Technical Expert*,
  *Frustrated User*, or *Business Executive* (Gemini structured-JSON output in
  live mode; a keyword heuristic in mock mode).
- **Grounded RAG** — answers are constrained to retrieved knowledge-base chunks
  with explicit anti-hallucination rules; the store uses **cosine** similarity so
  confidence scores are true cosine similarities.
- **Persona-adaptive responses** — three system-prompt templates tune depth,
  empathy, and brevity to the detected persona.
- **Three-trigger escalation** — hands off to a human on (1) low retrieval
  confidence, (2) sensitive billing/refund/legal/account-deletion intent, or
  (3) repeated frustration across turns — emitting a structured handoff JSON.
- **Persistent index** — embeddings are computed once and stored on disk; the app
  never re-embeds the corpus per turn.
- **Resilience** — every Gemini call is wrapped in exponential backoff with jitter.

---

## Project structure

```
.
├── data/                         # Knowledge base (.txt, .md, .pdf)
│   ├── api_troubleshooting.md    │   ├── login_troubleshooting.txt
│   ├── billing_policy.txt        │   ├── database_integration.md
│   ├── refund_policy.txt         │   ├── service_status.md
│   ├── account_management.md     │   ├── rate_limits.md
│   ├── getting_started.md        │   ├── webhooks.md
│   ├── security_faq.txt          │   ├── sso_and_mfa.md
│   ├── data_export.txt           │   └── password_reset_guide.pdf
├── src/
│   ├── config.py                 # Models, thresholds, mock switch (single source of truth)
│   ├── gemini_client.py          # Shared client + embed/generate + backoff + mock fallback
│   ├── classifier.py             # Persona detection
│   ├── rag_pipeline.py           # Loaders, chunking, ChromaDB (cosine), retrieval
│   ├── generator.py              # Persona prompt templates + grounded generation
│   └── escalator.py              # Escalation triggers + handoff JSON
├── scripts/
│   ├── make_pdf.py               # Generates data/password_reset_guide.pdf
│   └── run_scenarios.py          # Runs the 5 verification scenarios
├── tests/test_logic.py           # Offline unit tests (no API key)
├── app.py                        # Streamlit chat UI
├── requirements.txt
├── .env.example
└── README.md
```

---

## Setup

**Requirements:** Python 3.11+.

```bash
# 1. Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Add your Gemini API key (optional — omit to run in mock mode)
cp .env.example .env               # then edit .env and paste your key
# Get a key at https://aistudio.google.com/app/apikey

# 4. (Re)generate the PDF knowledge-base article  [optional; already committed]
python scripts/make_pdf.py

# 5. Build the vector index from data/  [optional; the app builds it on first run]
python -c "from src.rag_pipeline import build_index; build_index()"

# 6. Run the app
streamlit run app.py
```

Open the local URL Streamlit prints (default <http://localhost:8501>).

---

## Configuration

All settings live in [`src/config.py`](src/config.py) and can be overridden via
environment variables (or `.env`):

| Setting | Default | Meaning |
| --- | --- | --- |
| `GEMINI_API_KEY` | — | Gemini key; absence forces mock mode |
| `USE_MOCK` | auto | `true` forces offline mock mode even with a key |
| `GENERATION_MODEL` | `gemini-2.5-flash` | Chat/classification model |
| `EMBEDDING_MODEL` | `gemini-embedding-001` | Embedding model |
| `CHUNK_SIZE` / `CHUNK_OVERLAP` | `500` / `50` | RecursiveCharacterTextSplitter |
| `TOP_K` | `3` | Chunks retrieved per query |
| `CONFIDENCE_THRESHOLD` | `0.45` | Min cosine similarity before escalating |
| `FRUSTRATION_TURN_LIMIT` | `2` | Consecutive frustrated turns before escalating |

---

## Verification scenarios

Run the assignment's five test scenarios end-to-end:

```bash
python -m scripts.run_scenarios               # LIVE if a key is set in .env
USE_MOCK=true python -m scripts.run_scenarios # force offline mock
```

| # | Message (abridged) | Expected persona | Expected behavior |
| --- | --- | --- | --- |
| 1 | "…clear cookies? …nothing is loading…!" | Frustrated User | Empathize + simple steps |
| 2 | "…header parameters for bearer token auth?" | Technical Expert | Precise headers / code |
| 3 | "…uptime decreasing… timeline of billing disputes…" | Business Executive | Brief, timelines, impact |
| 4 | "…database integration… internal errors." | Technical Expert | Step-by-step resolution |
| 5 | "…duplicate charges. I demand an immediate refund!" | Frustrated User | **Escalate** → handoff JSON |

Offline unit tests (no key needed):

```bash
pytest
```

---

## Mock vs. Live mode

| | Mock mode (no key) | Live mode (key in `.env`) |
| --- | --- | --- |
| Classification | Keyword heuristic | Gemini structured JSON |
| Embeddings | Deterministic hashed vectors | `gemini-embedding-001` |
| Generation | Templated, context-grounded stand-in | `gemini-2.5-flash` |

Mock mode exists so the app, tests, and demo run with zero setup and never burn
API quota. The sidebar shows which mode is active.

---

## Deployment (Streamlit Community Cloud)

1. Push this repo to GitHub.
2. On <https://share.streamlit.io>, create an app pointing at `app.py`.
3. Under **Settings → Secrets**, add:
   ```toml
   GEMINI_API_KEY = "your_key_here"
   ```
   (`src/config.py` reads `st.secrets` automatically when env vars are absent.)
4. The first request builds the index (embeds the corpus once); it is cached
   thereafter.

---

## Design notes

- **Why cosine, not L2** — ChromaDB defaults to L2 distance. We configure the
  collection for cosine so `score = 1 − distance` is a real cosine similarity,
  which makes the `< 0.45` confidence threshold meaningful.
- **Three escalation triggers** — the reference design escalated only on low
  retrieval confidence. A refund demand (scenario 5) is *highly* retrievable yet
  must still reach a human, so we add **sensitivity** (classifier judgement +
  keyword guard) and **repeated-frustration** triggers. Sensitivity is
  deliberately narrower than the word "billing" so a high-level question about
  billing *timelines* (scenario 3) is answered, while a disputed charge on one's
  own account (scenario 5) escalates.
- **Embed once, query many** — the index is persistent; queries embed only the
  question, using `RETRIEVAL_QUERY` vs `RETRIEVAL_DOCUMENT` task hints for better
  retrieval.
- **`gemini_client.py`** centralizes client creation, backoff, and the mock
  switch so the domain modules stay focused and testable.

---

## Notes

- `.env`, `chroma_db*/`, and the virtualenv are git-ignored.
- If you change documents in `data/`, click **Rebuild index** in the sidebar (or
  rerun step 5).
# SupportAgent
