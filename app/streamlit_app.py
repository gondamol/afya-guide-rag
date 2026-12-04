"""Streamlit UI for afya-guide-rag.

uv run --extra app streamlit run app/streamlit_app.py
"""

from __future__ import annotations

import streamlit as st

from afya_guide_rag.budget import Budget, BudgetGuard, run_budget
from afya_guide_rag.config import Settings
from afya_guide_rag.generate import Assistant
from afya_guide_rag.retrieve import Retriever

SOURCES = {
    "who-pen-2020": "WHO PEN disease interventions for primary health care (2020)",
    "hearts-d-2020": "HEARTS D: diagnosis and management of type 2 diabetes (2020)",
    "hearts-protocols-2018": "HEARTS: evidence-based treatment protocols (2018)",
    "hearts-lifestyle-2018": "HEARTS: healthy-lifestyle counselling (2018)",
}
EXAMPLES = [
    "How should a person sit when their blood pressure is measured?",
    "What foot care advice should I give a person with diabetes?",
    "How much salt should an adult eat per day?",
    "What are the signs of low blood sugar?",
]

st.set_page_config(page_title="Afya Guide", page_icon="🩺", layout="centered")


@st.cache_resource
def load_retriever(index_dir: str, mode: str) -> Retriever:
    from pathlib import Path

    return Retriever.load(Path(index_dir), mode=mode)


def get_assistant(settings: Settings) -> Assistant:
    if "assistant" not in st.session_state:
        guard = BudgetGuard(
            Budget("session", settings.session_budget_usd), run_budget(settings.run_budget_usd)
        )
        retriever = load_retriever(str(settings.index_dir), settings.retrieval_mode)
        st.session_state.assistant = Assistant(settings, retriever, guard=guard)
    return st.session_state.assistant


settings = Settings.from_env()

st.title("Afya Guide")
st.caption(
    "Answers questions on hypertension and type 2 diabetes for community health "
    "workers, using only four public WHO guidance documents. Every point cites a "
    "document and page."
)
st.warning(
    "Decision support only, not a diagnosis. It never gives medicine doses: refer "
    "dosing questions to a clinician. Do not type names, phone numbers or ID numbers; "
    "they are removed before anything is sent, but it is safer not to enter them.",
    icon="⚠️",
)

try:
    assistant = get_assistant(settings)
except FileNotFoundError as exc:
    st.error(str(exc))
    st.stop()

with st.sidebar:
    st.subheader("Mode")
    if settings.mock_llm:
        st.info("MOCK_LLM=1: offline extractive answers, no API calls, $0.")
    else:
        st.success(f"Live: {settings.model}")
    session = assistant.guard.session
    st.metric("Session spend", f"${session.spent_usd:.4f}", f"cap ${session.cap_usd:.2f}")
    st.subheader("Sources")
    for doc_id, title in SOURCES.items():
        st.markdown(f"- `{doc_id}`: {title}")
    st.caption("Licence: CC BY-NC-SA 3.0 IGO. WHO does not endorse this tool.")

example = st.selectbox("Try an example", [""] + EXAMPLES)
question = st.text_area("Your question", value=example, height=80)

if st.button("Ask", type="primary", disabled=not question.strip()):
    with st.spinner("Searching the guidance..."):
        answer = assistant.ask(question)

    if answer.pii_counts:
        removed = ", ".join(
            f"{n} {kind.replace('_', ' ')}" for kind, n in answer.pii_counts.items()
        )
        st.info(f"Removed before sending: {removed}. Sent as: “{answer.question_scrubbed}”")

    if answer.status == "answered":
        st.markdown(answer.text)
    elif answer.status == "budget_exceeded":
        st.error("Spending limit reached for this session. " + answer.text)
    else:
        st.warning(answer.text)

    meta = f"{answer.latency_s:.2f}s · {answer.input_tokens}+{answer.output_tokens} tokens"
    meta += " · cached" if answer.cached else f" · ${answer.cost_usd:.4f}"
    st.caption(meta)

    if answer.hits:
        with st.expander("Retrieved passages"):
            for i, hit in enumerate(answer.hits, start=1):
                c = hit.chunk
                st.markdown(
                    f"**S{i} · {c.doc}, p. {c.page}** · score {hit.score:.2f}"
                    + (f" · _{c.section}_" if c.section else "")
                )
                st.text(c.text[:800])
