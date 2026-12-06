"""Utility functions for the Streamlit demo — stream parsing, formatting, helpers.

This module provides pure utility functions for:
    1. Parsing raw LangGraph v2 stream chunks into simplified demo events.
    2. Extracting answer text from parsed stream events.
    3. Formatting node names for human-readable display (Bahasa Indonesia).
    4. Extracting and deduplicating source metadata from final graph state.

All functions are pure — no external imports beyond stdlib + typing.
No Streamlit or LangChain imports are required.
"""

from typing import Any, Generator


def parse_stream_chunks(
    chunks: Generator[dict, None, None],
) -> Generator[dict, None, None]:
    """Parse raw LangGraph StreamParts into simplified demo events.

    Consumes the generator yielded by ``agentic_rag.stream_run()`` (v2 stream
    format with ``stream_mode=["updates", "messages"]``) and yields simplified
    dicts that are easier for a Streamlit frontend to consume.

    Each input chunk is a ``StreamPart`` dict with keys:
        - ``type``: ``"updates"`` or ``"messages"``
        - ``data``: the payload (structure varies by type)
        - ``ns``: namespace tuple (ignored here)

    For ``type == "updates"``:
        ``data`` is ``{"node_name": {state_update_dict}}``.
        Yields ``{"type": "node", "node": node_name, "state": state_update}``.

    For ``type == "messages"``:
        ``data`` is ``(AIMessageChunk, metadata_dict)``.
        - If ``msg.content`` is a non-empty string, yields
          ``{"type": "token", "content": msg.content}``.
        - If ``msg.content`` is empty but ``msg.tool_calls`` is non-empty,
          yields ``{"type": "tool_call", "tool_calls": msg.tool_calls}``.

    Args:
        chunks: Generator from ``agentic_rag.stream_run()`` yielding v2-format
            ``StreamPart`` dicts.

    Yields:
        Simplified event dicts with a ``"type"`` discriminator key.
    """
    for chunk in chunks:
        # LangGraph v2 stream yields tuples: ('messages', ...) or ('updates', ...)
        # Convert to dict format for consistent processing.
        if isinstance(chunk, tuple) and len(chunk) >= 2:
            chunk = {"type": chunk[0], "data": chunk[1]}

        if not isinstance(chunk, dict):
            continue
        chunk_type: str | None = chunk.get("type")
        data: Any = chunk.get("data")

        if chunk_type == "updates":
            # data is {"node_name": {state_updates}}
            if not isinstance(data, dict):
                continue
            for node_name, state_update in data.items():
                yield {
                    "type": "node",
                    "node": node_name,
                    "state": state_update,
                }

        elif chunk_type == "messages":
            # data is (AIMessageChunk, metadata_dict)
            if not isinstance(data, (tuple, list)) or len(data) != 2:
                continue
            msg, metadata = data

            # Extract which LangGraph node produced this message so callers
            # can filter tokens (e.g., only show synthesize_answer output).
            node_name: str = ""
            if isinstance(metadata, dict) and metadata is not None:
                node_name = metadata.get("langgraph_node", "")

            # LLM text token — non-empty string content
            content: Any = getattr(msg, "content", "")
            if isinstance(content, str) and content:
                yield {"type": "token", "content": content, "node": node_name}

            # Tool call invocation — tool_calls attribute is non-empty
            tool_calls: Any = getattr(msg, "tool_calls", None)
            if tool_calls:
                yield {"type": "tool_call", "tool_calls": tool_calls, "node": node_name}


def extract_answer_from_stream(chunks: Generator[dict, None, None]) -> str:
    """Accumulate all token events from a parsed stream into the final answer.

    Convenience wrapper that iterates over the output of
    :func:`parse_stream_chunks` and collects all ``token``-type content into
    a single string.

    Args:
        chunks: Generator of parsed event dicts (from
            :func:`parse_stream_chunks`).

    Returns:
        The full accumulated answer text. Returns an empty string if no
        token events are found.
    """
    tokens: list[str] = []
    for event in chunks:
        if event.get("type") == "token":
            content: str = event.get("content", "")
            if content:
                tokens.append(content)
    return "".join(tokens)


def format_node_display_name(node_name: str) -> str:
    """Convert an internal snake_case node name to a human-readable label.

    Maps LangGraph node names to user-facing Indonesian-language labels
    for display in the Streamlit demo UI.

    Mapping:
        - ``decompose_question``  → ``Menganalisis pertanyaan...``
        - ``generate_query``      → ``Membuat query pencarian...``
        - ``retrieve``            → ``Mencari dokumen...``
        - ``collect_contexts``    → ``Mengumpulkan konteks...``
        - ``grade_sub_questions`` → ``Mengecek relevansi...``
        - ``rewrite_query``       → ``Menyusun ulang query...``
        - ``synthesize_answer``   → ``Menyusun jawaban...``

    Unknown node names are returned as-is with ``...`` appended (unless
    they already end with ``...``).

    Args:
        node_name: Internal LangGraph node name (e.g. ``"decompose_question"``).

    Returns:
        Human-readable Indonesian display label.
    """
    mapping: dict[str, str] = {
        "decompose_question": "Menganalisis pertanyaan...",
        "generate_query": "Membuat query pencarian...",
        "retrieve": "Mencari dokumen...",
        "collect_contexts": "Mengumpulkan konteks...",
        "grade_sub_questions": "Mengecek relevansi...",
        "rewrite_query": "Menyusun ulang query...",
        "synthesize_answer": "Menyusun jawaban...",
    }
    if node_name in mapping:
        return mapping[node_name]

    # Fallback: append ellipsis if not already present
    if not node_name.endswith("..."):
        return node_name + "..."
    return node_name


def extract_sources(state: dict) -> list[dict]:
    """Extract and deduplicate source metadata from the final graph state.

    The agentic RAG graph stores retrieved document headers in the state
    under the key ``"sources"``. Each source entry is a dict with keys
    ``header_1``, ``header_2``, and ``header_3`` representing the document
    hierarchy (chapter → section → subsection).

    Duplicates are removed based on all three header values matching.

    Args:
        state: Final state dict from ``agentic_rag.run()`` or the raw
            ``AgentState`` from ``graph.invoke()``. Must contain a
            ``"sources"`` key with a list of source dicts.

    Returns:
        Deduplicated list of unique source entries. Returns an empty list
        if ``"sources"`` is missing, not a list, or empty.
    """
    sources: Any = state.get("sources", [])
    if not isinstance(sources, list):
        return []

    seen: set[tuple[str | None, str | None, str | None]] = set()
    unique_sources: list[dict] = []

    for source in sources:
        if not isinstance(source, dict):
            continue

        # Extract header values; use None as the sentinel for missing keys
        h1: str | None = source.get("header_1")
        h2: str | None = source.get("header_2")
        h3: str | None = source.get("header_3")
        key: tuple[str | None, str | None, str | None] = (h1, h2, h3)

        if key not in seen:
            seen.add(key)
            unique_sources.append(source)

    return unique_sources
