"""Streamlit UI components for the Self-Correcting RAG demo.

This module provides reusable Streamlit components that ``demo.py`` imports
and uses to build the thesis defense (sidang skripsi) demo interface.
All user-facing strings are in Bahasa Indonesia.

Components
----------
- ``render_input_section`` — Question selector, custom text input, and run button.
- ``render_trace_stream`` — Real-time agent execution timeline during streaming.
- ``render_comparison_panel`` — Side-by-side Conventional vs Agentic RAG answers.
- ``render_metrics_summary`` — Execution statistics after the agent completes.
"""

from typing import Generator

import streamlit as st

from demo.utils import extract_sources, format_node_display_name

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

PRE_DEFINED_QUESTIONS: list[str] = [
    "Apa saja kelas perkuliahan di NPU?",  # S1 — single, easy
    "Berapa biaya UKT, SKS, dan herregistrasi?",  # S2 — multi-part, medium
    "Bagaimana format penulisan ilmiah?",  # S3 — terminologi mismatch
    "Apa syarat mengikuti ujian akhir?",  # S2 — detail
    "Berapa lama masa studi maksimal S1?",  # S1 — single
]

CUSTOM_OPTION: str = "✏️ Tulis pertanyaan sendiri..."

# Maps LangGraph node names to display emojis for the trace timeline.
# The gear emoji is the fallback for any unrecognised node name.
_NODE_EMOJI_MAP: dict[str, str] = {
    "decompose_question": "🔍",
    "generate_query": "📝",
    "retrieve": "📡",
    "collect_contexts": "📦",
    "grade_sub_questions": "⭐",
    "rewrite_query": "🔄",
    "synthesize_answer": "✨",
}


# ---------------------------------------------------------------------------
# Private helpers
# ---------------------------------------------------------------------------


def _node_emoji(node_name: str) -> str:
    """Return the display emoji for a given LangGraph node name.

    Args:
        node_name: Internal snake-case node name (e.g. ``"decompose_question"``).

    Returns:
        Emoji string. Falls back to a generic gear emoji for unknown nodes.
    """
    return _NODE_EMOJI_MAP.get(node_name, "⚙️")


def _render_node_timeline(node_history: list[str]) -> str:
    """Build a markdown timeline string from the ordered list of visited nodes.

    Each node is rendered as ``{emoji} **{label}**`` with a blank-line
    separator for visual spacing.

    Args:
        node_history: Ordered list of node names that have been visited
            so far during this execution.

    Returns:
        A markdown-formatted string ready for ``st.markdown()``.
    """
    lines: list[str] = []
    for node in node_history:
        emoji = _node_emoji(node)
        label = format_node_display_name(node)
        lines.append(f"{emoji} **{label}**")
    return "\n\n".join(lines)


# ---------------------------------------------------------------------------
# Public components
# ---------------------------------------------------------------------------


def render_input_section() -> str | None:
    """Render the question input section.

    Provides a ``st.selectbox`` with 5 pre-defined questions and a
    "Tulis pertanyaan sendiri..." option. When the custom option is
    selected a ``st.text_input`` appears for free-form entry.

    A primary ``st.button("▶ Jalankan Agent")`` triggers execution.
    The selected question is persisted in ``st.session_state`` across
    reruns so the UI maintains its state after a button click.

    Returns:
        The question string (non-empty, stripped) when the run button is
        clicked, otherwise ``None``.
    """
    # Build the full option list: pre-defined questions + custom option
    options: list[str] = PRE_DEFINED_QUESTIONS + [CUSTOM_OPTION]

    # Restore previously selected index from session state
    default_idx: int = st.session_state.get("_q_idx", 0)
    if default_idx >= len(options):
        default_idx = 0

    selected: str = st.selectbox(
        "Pilih pertanyaan contoh:",
        options=options,
        index=default_idx,
        key="_q_selector",
        help="Pilih pertanyaan yang sudah disediakan atau tulis sendiri.",
    )

    # Determine the actual question text
    if selected == CUSTOM_OPTION:
        question: str = st.text_input(
            "Atau tulis pertanyaan Anda sendiri:",
            value=st.session_state.get("_custom_q", ""),
            placeholder="Contoh: Apa syarat kelulusan?",
            key="_q_custom",
        )
        st.session_state._custom_q = question
        st.session_state._q_idx = len(options) - 1
    else:
        question = selected
        st.session_state._q_idx = options.index(selected)

    # Run button — full width, primary style
    run_pressed: bool = st.button(
        "▶ Jalankan Agent",
        type="primary",
        use_container_width=True,
    )

    if run_pressed and question.strip():
        # Persist the question for downstream use in demo.py
        st.session_state._run_question = question.strip()
        # Clear any previous results so the UI starts fresh
        st.session_state.pop("_answer", None)
        st.session_state.pop("_final_state", None)
        return question.strip()

    return None


def render_trace_stream(
    stream_events: Generator[dict, None, None],
) -> str:
    """Render a live-updating execution trace during agent streaming.

    Uses ``st.status()`` as a progress container that updates its label
    as each node executes. Inside the container a timeline of visited
    nodes is rendered progressively alongside the accumulating answer
    text.

    Args:
        stream_events: Generator of parsed event dicts from
            :func:`demo.utils.parse_stream_chunks`. Expected event types:
            ``"node"``, ``"token"``, and ``"tool_call"`` (tool calls are
            acknowledged but not rendered).

    Returns:
        The fully accumulated answer string after all events have been
        consumed.

    Note:
        This function **must** be called inside the button-click execution
        path (i.e. while the agent is actively streaming) so that
        Streamlit can push incremental UI updates via the status
        container's websocket connection.
    """
    node_history: list[str] = []
    answer_chunks: list[str] = []

    with st.status("🚀 Memulai agent...", expanded=True) as status:
        trace_placeholder = st.empty()
        answer_placeholder = st.empty()

        for event in stream_events:
            event_type: str | None = event.get("type")

            if event_type == "node":
                node_name: str = event.get("node", "")
                if node_name and node_name not in node_history:
                    node_history.append(node_name)
                    display_name: str = format_node_display_name(node_name)
                    status.update(label=f"⏳ {display_name}")

                    # Re-render the complete node timeline
                    timeline_md = _render_node_timeline(node_history)
                    trace_placeholder.markdown(timeline_md)

            elif event_type == "token":
                # Only accumulate tokens from synthesize_answer — other nodes
                # (decompose, grade, rewrite) also produce LLM output that
                # should NOT appear in the final answer display.
                content: str = event.get("content", "")
                node: str = event.get("node", "")
                if content and node == "synthesize_answer":
                    answer_chunks.append(content)
                    current_text: str = "".join(answer_chunks)
                    # Show a trailing cursor indicator while streaming
                    answer_placeholder.markdown(
                        f"### Jawaban\n\n{current_text}▌"
                    )

        # Mark the overall status as complete
        status.update(label="✅ Agent selesai", state="complete")

    return "".join(answer_chunks)


def render_comparison_panel(agentic_answer: str) -> None:
    """Render a side-by-side comparison of Conventional vs Agentic RAG answers.

    Displayed inside a collapsed ``st.expander``. The conventional answer
    is read from ``st.session_state.conventional_answer`` (populated by
    ``demo.py`` after running the conventional RAG pipeline). If no
    conventional answer is available an informational placeholder is
    shown instead.

    Args:
        agentic_answer: The answer string produced by the Self-Correcting
            Agent RAG pipeline.
    """
    conventional_answer: str | None = st.session_state.get("conventional_answer")

    with st.expander("📊 Perbandingan: Conventional vs Agentic RAG"):
        col_left, col_right = st.columns(2)

        with col_left:
            st.markdown("### Conventional RAG")
            if conventional_answer:
                st.markdown(conventional_answer)
            else:
                st.info("Jalankan perbandingan untuk melihat hasil.", icon="ℹ️")

        with col_right:
            st.markdown("### Agentic RAG (Self-Correcting)")
            if agentic_answer:
                st.markdown(agentic_answer)
            else:
                st.info("Jalankan demo untuk melihat hasil.", icon="ℹ️")


def render_metrics_summary(state: dict) -> None:
    """Display execution metrics in a summary panel using ``st.metric``.

    Metrics shown in a 3-column layout:

    - **Iterasi Pencarian**: Number of retrieval iterations performed.
    - **Sub-Pertanyaan**: Count of decomposed sub-questions (0 for
      single-intent questions).
    - **Sumber Digunakan**: Number of unique document sources used.

    Sources are deduplicated via :func:`demo.utils.extract_sources`.

    Args:
        state: Final state dict from ``agentic_rag.run()``. Expected
            keys — ``iterations`` (int), ``sub_questions`` (list[str]),
            and ``sources`` (list[dict]).
    """
    iterations: int = state.get("iterations", 0)
    sub_qs: list[str] = state.get("sub_questions", [])
    sources: list[dict] = extract_sources(state)

    col1, col2, col3 = st.columns(3)
    col1.metric("Iterasi Pencarian", iterations)
    col2.metric("Sub-Pertanyaan", len(sub_qs))
    col3.metric("Sumber Digunakan", len(sources))
