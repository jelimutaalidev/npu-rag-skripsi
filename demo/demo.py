"""Main Streamlit demo for Self-Correcting RAG — Thesis Defense (Sidang Skripsi).

This is the entry point for the interactive demo shown during the thesis
defense (sidang skripsi). It ties together all agentic RAG components into
a single Streamlit application with:

- Pre-defined example questions + custom question input
- Real-time streaming of agent execution trace (node timeline + token output)
- Metrics summary (retrieval iterations, sub-questions, sources used)
- Side-by-side comparison panel (Conventional vs Agentic RAG)
- Expandable technical detail section for examiners (penguji)

Usage:
    streamlit run demo/demo.py
"""

import os
import sys

# Ensure project root is on sys.path so `from demo.xxx` works
# regardless of which directory streamlit is launched from.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from typing import Any, Generator

import streamlit as st
from dotenv import load_dotenv

from demo.components import (
    render_comparison_panel,
    render_input_section,
    render_metrics_summary,
    render_trace_stream,
)
from demo.utils import parse_stream_chunks

load_dotenv()


# ---------------------------------------------------------------------------
# Cached initialization
# ---------------------------------------------------------------------------
@st.cache_resource
def init_agent() -> Any:
    """Initialize LLM, retriever, and build the agentic RAG pipeline.

    Cached by Streamlit — runs only once per session. Subsequent calls
    return the previously built agent function handle.

    Returns:
        A callable ``run`` with a ``stream_run(question)`` method attached.
        See ``src.agentic_rag.build_agentic_rag`` for details.
    """
    from langchain_core.rate_limiters import InMemoryRateLimiter
    from langchain_groq import ChatGroq
    from src.agentic_rag import build_agentic_rag
    from src.ingest import get_embeddings, load_chroma

    rpm_limiter = InMemoryRateLimiter(
        requests_per_second=30 / 60,
        check_every_n_seconds=0.1,
        max_bucket_size=30,
    )
    llm = ChatGroq(
        model="openai/gpt-oss-120b",
        temperature=0,
        rate_limiter=rpm_limiter,
    )
    embeddings = get_embeddings()
    vector_store = load_chroma()
    retriever = vector_store.as_retriever(search_kwargs={"k": 3})
    agent_fn = build_agentic_rag(retriever, llm)
    return agent_fn


# ---------------------------------------------------------------------------
# Session state defaults
# ---------------------------------------------------------------------------
_DEFAULT_SESSION: dict[str, Any] = {
    "answer": "",
    "final_state": None,
    "question": "",
    "custom_q": "",
}

for key, default in _DEFAULT_SESSION.items():
    if key not in st.session_state:
        st.session_state[key] = default


# ---------------------------------------------------------------------------
# Page configuration
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Self-Correcting RAG — Demo Sidang",
    page_icon="🎓",
    layout="wide",
)

st.title("🎓 Self-Correcting RAG — Demo Interaktif")
st.caption(
    "Sidang Skripsi — Sistem Temu Kembali Informasi dengan Self-Correcting Agent"
)


# ---------------------------------------------------------------------------
# Helper: capture state from streaming updates
# ---------------------------------------------------------------------------
def _capture_state_from_stream(
    raw_stream: Generator[dict, None, None],
    accumulated_state: dict,
) -> Generator[dict, None, None]:
    """Wrap a LangGraph stream generator, capturing state updates in-place.

    Each ``"updates"`` chunk is inspected for node-returned dicts which are
    merged into ``accumulated_state`` **in place**. The original chunk is
    yielded unmodified so downstream processing (``parse_stream_chunks``)
    is unaffected.

    Args:
        raw_stream: Generator of LangGraph v2 StreamPart dicts from
            ``agent_fn.stream_run()``. Each dict has keys ``type``,
            ``data``, and ``ns``.
        accumulated_state: Mutable dict that receives merged state updates.
            This is mutated **in place** — the caller must snapshot it
            (e.g. ``dict(accumulated_state)``) after the stream is
            exhausted.

    Yields:
        Unmodified StreamPart dicts from ``raw_stream``.
    """
    for chunk in raw_stream:
        # LangGraph v2 stream yields tuples: ('messages', ...) or ('updates', ...)
        # Convert to dict format for consistent processing.
        if isinstance(chunk, tuple) and len(chunk) >= 2:
            chunk = {"type": chunk[0], "data": chunk[1]}

        if not isinstance(chunk, dict):
            yield chunk
            continue
        if chunk.get("type") == "updates":
            data: Any = chunk.get("data", {})
            if isinstance(data, dict):
                for node_name, state_update in data.items():
                    if isinstance(state_update, dict):
                        accumulated_state.update(state_update)
        yield chunk


# ---------------------------------------------------------------------------
# Main flow
# ---------------------------------------------------------------------------

# 1. Render the input section — returns a question string **only** when the
#    "Jalankan Agent" button is clicked. Otherwise returns ``None``.
question: str | None = render_input_section()

# 2. When the user clicks the run button, execute the agent and stream
#    the execution trace in real-time.
if question:
    # Clear any previous run's results so the UI starts fresh
    st.session_state.answer = ""
    st.session_state.final_state = None

    success: bool = False
    debug_log: list[str] = []
    try:
        agent_fn: Any = init_agent()

        # Start streaming the agent execution (LangGraph v2 stream format)
        raw_chunks: Generator[dict, None, None] = agent_fn.stream_run(question)

        # Capture state updates that flow through the stream
        accumulated_state: dict = {}

        def _debug_capture(raw_stream, acc_state):
            """Wrap stream with debug logging."""
            chunk_count = 0
            for chunk in raw_stream:
                chunk_type_raw = type(chunk).__name__
                if isinstance(chunk, tuple) and len(chunk) >= 2:
                    chunk = {"type": chunk[0], "data": chunk[1]}
                if not isinstance(chunk, dict):
                    debug_log.append(f"SKIP non-dict: {chunk_type_raw}")
                    yield chunk
                    continue
                ctype = chunk.get("type", "?")
                chunk_count += 1
                if chunk_count <= 5 or ctype == "updates":
                    debug_log.append(f"CHUNK #{chunk_count} type={ctype} raw={chunk_type_raw}")
                if ctype == "updates":
                    data = chunk.get("data", {})
                    if isinstance(data, dict):
                        for node_name, state_update in data.items():
                            if isinstance(state_update, dict):
                                acc_state.update(state_update)
                                debug_log.append(f"  UPDATE {node_name}: keys={list(state_update.keys())}")
                yield chunk
            debug_log.append(f"TOTAL chunks: {chunk_count}")

        state_captured = _debug_capture(raw_chunks, accumulated_state)

        # Parse raw StreamPart dicts into simplified demo events
        parsed_events: Generator[dict, None, None] = parse_stream_chunks(
            state_captured,
        )

        # Render real-time trace — blocks until the stream is exhausted
        answer: str = render_trace_stream(parsed_events)

        # Snapshot the accumulated state and normalise key names for metrics.
        #
        # The internal ``AgentState`` uses ``iteration`` (singular) but
        # ``render_metrics_summary`` expects ``iterations`` (plural) to
        # match the return-format of ``agent_fn.run()``.
        final_state: dict = dict(accumulated_state)
        if "iteration" in final_state and "iterations" not in final_state:
            final_state["iterations"] = final_state["iteration"]

        # Persist results in session state so they survive the rerun
        st.session_state.answer = answer
        st.session_state.final_state = final_state
        st.session_state.question = question
        st.session_state.debug_log = debug_log
        success = True

    except Exception as exc:
        st.error(
            f"Terjadi kesalahan saat menjalankan agent: {exc!s}",
            icon="🚨",
        )
        # Clear partial results so the idle message displays correctly
        st.session_state.answer = ""
        st.session_state.final_state = None

    # ``st.rerun()`` is deliberately placed *outside* the ``try`` block so
    # that a ``RerunException`` (if raised by the Streamlit runtime) is
    # never swallowed by our ``except Exception`` handler.
    if success:
        st.rerun()

# 3. Display results from a previous (completed) run
if st.session_state.get("answer"):
    st.divider()

    final_state: dict | None = st.session_state.final_state
    if final_state:
        render_metrics_summary(final_state)

    render_comparison_panel(st.session_state.answer)

    # Expandable technical detail section — useful when examiners (penguji)
    # ask about the internal workings of the agent
    with st.expander("📋 Detail Teknis", expanded=False):
        st.json(final_state)

# 4. Idle state — no question has been processed yet
if not st.session_state.get("answer"):
    st.info(
        "Pilih pertanyaan dari daftar atau tulis pertanyaan sendiri, "
        "lalu klik **▶ Jalankan Agent** untuk memulai demo.",
        icon="💡",
    )

# 5. Debug panel in sidebar — always visible after a run
with st.sidebar:
    st.markdown("---")
    st.markdown("### 🐛 Debug Log")
    debug_log = st.session_state.get("debug_log", [])
    if debug_log:
        for line in debug_log:
            st.code(line, language=None)
    else:
        st.caption("Belum ada debug data. Jalankan query terlebih dahulu.")
