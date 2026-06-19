"""Persona-Adaptive Customer Support Agent — Streamlit chat UI.

Wires the full workflow: classify persona → retrieve context → escalation check →
adaptive response or human handoff. Run with:  streamlit run app.py
"""
import streamlit as st

from src import classifier, config, generator, rag_pipeline

PERSONA_ICON = {
    "Technical Expert": "🔧",
    "Frustrated User": "😟",
    "Business Executive": "📊",
}
REASON_LABEL = {
    "sensitive_topic": "Sensitive account/billing/legal issue",
    "low_retrieval_confidence": "Low retrieval confidence",
    "repeated_frustration": "Repeated, unresolved frustration",
}

SAMPLE_SCENARIOS = [
    "Where is the guide to clear cookies? It's been an hour and nothing is loading on your interface!",
    "What are the header parameter requirements for your bearer token auth implementation?",
    "Our operational uptime is decreasing. We need a timeline of when billing disputes are resolved.",
    "I'm experiencing an issue with your database integration that's causing internal errors.",
    "My billing statement has unexpected duplicate charges. I demand an immediate refund!",
]

st.set_page_config(page_title="Persona-Adaptive Support Agent", page_icon="🎧", layout="centered")


@st.cache_resource(show_spinner="Building knowledge-base index…")
def load_pipeline():
    """Build/load the persistent index once per session (cached across reruns)."""
    return rag_pipeline.build_index(verbose=False)


def init_state():
    st.session_state.setdefault("messages", [])
    st.session_state.setdefault("consecutive_frustration", 0)


def render_message(msg: dict):
    """Render one stored chat message (user or assistant)."""
    if msg["role"] == "user":
        with st.chat_message("user"):
            st.markdown(msg["content"])
        return

    with st.chat_message("assistant"):
        persona = msg.get("persona")
        if persona:
            st.caption(f"{PERSONA_ICON.get(persona, '🎧')} Persona: **{persona}** "
                       f"· confidence {msg.get('confidence', 0):.2f}")
        if msg.get("escalated"):
            st.warning(f"🚨 Escalated to a human agent — "
                       f"{REASON_LABEL.get(msg.get('reason'), 'human review')}")
        st.markdown(msg["content"])

        if msg.get("handoff_summary"):
            with st.expander("🧾 Human handoff (structured JSON)", expanded=True):
                st.json(msg["handoff_summary"])

        sources = msg.get("sources") or []
        if sources:
            with st.expander(f"📚 Retrieved context ({len(sources)} chunks)"):
                for s in sources:
                    st.markdown(f"**{s['source']}** · score `{s['score']:.3f}`")
                    st.caption(s["text"][:400] + ("…" if len(s["text"]) > 400 else ""))


def handle_input(user_input: str, pipeline):
    """Run one full turn through the agent and store both messages."""
    st.session_state.messages.append({"role": "user", "content": user_input})
    render_message(st.session_state.messages[-1])

    with st.chat_message("assistant"):
        with st.spinner("Thinking…"):
            classification = classifier.classify_customer_persona(user_input)

            # Track consecutive frustrated turns (drives the frustration trigger).
            if classification["persona"] == "Frustrated User":
                st.session_state.consecutive_frustration += 1
            else:
                st.session_state.consecutive_frustration = 0
            conv_state = {"consecutive_frustration": st.session_state.consecutive_frustration}

            context_chunks = pipeline.retrieve_context(user_input)
            result = generator.generate_adaptive_response(
                user_input, classification, context_chunks, conv_state
            )

    assistant_msg = {
        "role": "assistant",
        "content": result["response"],
        "persona": classification["persona"],
        "confidence": classification["confidence"],
        "escalated": result["escalated"],
        "reason": result["escalation_reason"],
        "handoff_summary": result["handoff_summary"],
        "sources": context_chunks,
    }
    st.session_state.messages.append(assistant_msg)
    render_message(assistant_msg)


def sidebar(pipeline):
    with st.sidebar:
        st.header("Agent status")
        if config.USE_MOCK:
            st.warning("**MOCK mode** — no API key detected.\nResponses are offline stand-ins.")
        else:
            st.success("**LIVE mode** — using Google Gemini.")

        st.markdown(
            f"- **Generation model:** `{config.GENERATION_MODEL}`\n"
            f"- **Embedding model:** `{config.EMBEDDING_MODEL}`\n"
            f"- **Indexed chunks:** `{pipeline.count()}`\n"
            f"- **Top-K:** `{config.TOP_K}` · **Confidence ≥** `{config.CONFIDENCE_THRESHOLD}`\n"
            f"- **Frustration limit:** `{config.FRUSTRATION_TURN_LIMIT}` turns"
        )

        if st.button("🔄 Rebuild index", use_container_width=True):
            rag_pipeline.build_index(rebuild=True, verbose=False)
            load_pipeline.clear()
            st.rerun()

        st.divider()
        st.subheader("Try a scenario")
        for i, scenario in enumerate(SAMPLE_SCENARIOS, 1):
            if st.button(f"Scenario {i}", use_container_width=True, help=scenario):
                st.session_state["queued"] = scenario
                st.rerun()

        st.divider()
        if st.button("🧹 Clear conversation", use_container_width=True):
            st.session_state.messages = []
            st.session_state.consecutive_frustration = 0
            st.rerun()


def main():
    init_state()
    pipeline = load_pipeline()

    st.title("🎧 Persona-Adaptive Support Agent")
    st.caption("Classifies your communication style, answers from a grounded "
               "knowledge base, and escalates to a human when needed.")
    sidebar(pipeline)

    for msg in st.session_state.messages:
        render_message(msg)

    typed = st.chat_input("Ask the support agent a question…")
    queued = st.session_state.pop("queued", None)  # always clear any queued sample
    user_input = typed or queued
    if user_input:
        handle_input(user_input, pipeline)


if __name__ == "__main__":
    main()
