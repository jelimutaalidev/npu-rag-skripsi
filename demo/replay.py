"""Replay layer — serves recorded eval results as demo state.

Why replay? Live agent runs are non-deterministic (LLM sampling at temp=0 is
NOT guaranteed deterministic on Groq/vLLM), so a live run can diverge from the
recorded thesis results. For demo questions we replay the exact recorded
final_state (results_FINAL.json + results_FINAL_phase1.json) so the frontend
always shows the same result as the thesis tables. Free-form / unknown
questions still run live through the normal pipeline.

This module is pure Python (no FastAPI/LangChain imports) so it is unit-testable
without API keys.
"""
from __future__ import annotations

import json
import os
from typing import Any, Optional


# ---------------------------------------------------------------------------
# Loading recorded results
# ---------------------------------------------------------------------------

def load_recorded(results_path: str, phase1_path: Optional[str] = None) -> dict:
    """Load results_FINAL.json (+ phase1 for sub_answers) into a lookup dict.

    Returns:
        dict mapping question text -> {
            "agentic": agentic question entry,
            "baseline": baseline question entry (same idx),
            "phase1":   first agentic_runs entry matching question (or None),
        }
    """
    with open(results_path, "r", encoding="utf-8") as f:
        results = json.load(f)

    agentic_questions = results.get("agentic", {}).get("questions", [])
    baseline_questions = results.get("baseline", {}).get("questions", [])

    baseline_by_idx = {q.get("idx"): q for q in baseline_questions}

    recorded: dict[str, dict] = {}
    for aq in agentic_questions:
        question = aq.get("question", "")
        if not question:
            continue
        recorded[question] = {
            "agentic": aq,
            "baseline": baseline_by_idx.get(aq.get("idx")),
            "phase1": None,
        }

    if phase1_path and os.path.exists(phase1_path):
        with open(phase1_path, "r", encoding="utf-8") as f:
            phase1 = json.load(f)
        runs = phase1.get("agentic_runs", [])
        by_question: dict[str, dict] = {}
        for run in runs:
            q = run.get("question", "")
            if q and q not in by_question:
                by_question[q] = run
        for question in recorded:
            if question in by_question:
                recorded[question]["phase1"] = by_question[question]

    return recorded


def find_recorded(recorded: dict, question: str) -> Optional[dict]:
    """Return the recorded entry for an exact question match, else None."""
    if not recorded:
        return None
    entry = recorded.get(question)
    if entry is None:
        # Fall back to a whitespace-normalized lookup to be forgiving.
        norm = " ".join(question.split())
        for q, e in recorded.items():
            if " ".join(q.split()) == norm:
                return e
    return entry


# ---------------------------------------------------------------------------
# ChromaDB chunk index (content -> headers) for raw_chunks reconstruction
# ---------------------------------------------------------------------------

def build_chunk_index(chroma_get: dict) -> dict:
    """Build {document_content: {header_1, header_2, header_3}} from vs.get(...).

    Args:
        chroma_get: dict from Chroma.collection.get(include=["documents", "metadatas"])
            with keys "documents" and "metadatas" (parallel lists).
    """
    docs = chroma_get.get("documents", []) or []
    metas = chroma_get.get("metadatas", []) or []
    index: dict[str, dict] = {}
    for content, meta in zip(docs, metas):
        if not content:
            continue
        meta = meta or {}
        index[content] = {
            "header_1": meta.get("Header 1"),
            "header_2": meta.get("Header 2"),
            "header_3": meta.get("Header 3"),
        }
    return index


# ---------------------------------------------------------------------------
# raw_chunks / sources reconstruction
# ---------------------------------------------------------------------------

def build_raw_chunks(contexts: list[str], chunk_index: dict) -> list[dict]:
    """Reconstruct individual chunks (+ headers) from recorded contexts.

    Recorded contexts are the "\n\n".join of the chunks returned by one
    retrieval round. We split on the join separator and exact-match each
    segment back to the ChromaDB document to recover its headers.
    """
    chunks: list[dict] = []
    seen: set[tuple] = set()
    for ctx in contexts:
        if not ctx:
            continue
        for segment in ctx.split("\n\n"):
            segment = segment.strip()
            if not segment:
                continue
            meta = chunk_index.get(segment)
            key = (segment,)
            if meta is not None:
                key = (segment, meta.get("header_1"), meta.get("header_2"))
            if key in seen:
                continue
            seen.add(key)
            chunks.append({
                "content": segment,
                "header_1": meta.get("header_1") if meta else "",
                "header_2": meta.get("header_2") if meta else "",
                "header_3": meta.get("header_3") if meta else None,
            })
    return chunks


def build_sources(raw_chunks: list[dict]) -> list[dict]:
    """Dedupe raw_chunks down to unique (header_1, header_2) source pairs."""
    sources: list[dict] = []
    seen: set[tuple] = set()
    for c in raw_chunks:
        key = (c.get("header_1"), c.get("header_2"))
        if key in seen:
            continue
        seen.add(key)
        sources.append({"header_1": c.get("header_1", ""), "header_2": c.get("header_2", "")})
    return sources


# ---------------------------------------------------------------------------
# routing_log / sub_answers reconstruction
# ---------------------------------------------------------------------------

def build_routing_log(
    iterations: int,
    n_queries: int,
    total_sub: int,
    found_final: int,
) -> list[dict]:
    """Reconstruct the graph routing log from recorded iteration metadata.

    The recorded data stores only iterations + queries, not the per-iteration
    found counts. We reconstruct the decision path consistent with the graph
    (found_any => synthesize else rewrite) and the recorded final outcome:
    every non-final query round ended in rewrite_query (0 found), the final
    round ended in synthesize_answer (found_final/total_sub found).
    """
    log: list[dict] = []
    for i in range(n_queries):
        is_last = i == n_queries - 1
        if is_last:
            log.append({
                "from": "grade_sub_questions",
                "to": "synthesize_answer",
                "reason": f"Sub-questions found: {found_final}/{total_sub}",
                "iteration": i,
            })
        else:
            log.append({
                "from": "grade_sub_questions",
                "to": "rewrite_query",
                "reason": f"Sub-questions found: 0/{total_sub}",
                "iteration": i,
            })
            log.append({
                "from": "rewrite_query",
                "to": "generate_query",
                "reason": f"Self-correction iteration {i + 1}/5",
                "iteration": i + 1,
            })
    return log


def build_sub_answers(sub_questions: list[str], phase1_sub_answers: Optional[list]) -> list[dict]:
    """Build sub_answers with found flags (from phase1) + reasoning text."""
    phase_map = {}
    if phase1_sub_answers:
        for sa in phase1_sub_answers:
            if isinstance(sa, dict) and sa.get("sub_q"):
                phase_map[sa["sub_q"]] = sa

    results = []
    for sq in sub_questions:
        stored = phase_map.get(sq)
        if isinstance(stored, dict) and "found" in stored:
            found = bool(stored["found"])
        else:
            found = True
        results.append({
            "sub_q": sq,
            "found": found,
            "reasoning": "YA — dokumen mengandung informasi spesifik yang menjawab sub-pertanyaan."
            if found else "TIDAK — informasi untuk sub-pertanyaan tidak ditemukan dalam konteks.",
        })
    return results


# ---------------------------------------------------------------------------
# final_state assembly
# ---------------------------------------------------------------------------

def build_final_state(entry: dict, chunk_index: dict) -> dict:
    """Build the full final_state payload the React frontend renders."""
    agentic = entry["agentic"]
    baseline = entry["baseline"] or {}
    phase1 = entry.get("phase1")

    raw_chunks = build_raw_chunks(agentic.get("contexts", []), chunk_index)
    sources = build_sources(raw_chunks)

    sub_questions = agentic.get("sub_questions", [])
    phase1_sub_answers = phase1.get("sub_answers") if phase1 else None
    sub_answers = build_sub_answers(sub_questions, phase1_sub_answers)

    found_final = sum(1 for s in sub_answers if s["found"])
    routing_log = build_routing_log(
        iterations=agentic.get("iterations", 0),
        n_queries=len(agentic.get("previous_queries", [])),
        total_sub=len(sub_questions),
        found_final=found_final,
    )

    baseline_chunks = []
    b_contexts = baseline.get("contexts", []) or []
    b_sources = baseline.get("sources", []) or []
    for i in range(max(len(b_contexts), len(b_sources))):
        src = b_sources[i] if i < len(b_sources) else {}
        baseline_chunks.append({
            "content": b_contexts[i] if i < len(b_contexts) else "",
            "header_1": (src or {}).get("header_1", ""),
            "header_2": (src or {}).get("header_2", ""),
        })

    return {
        "answer": agentic.get("answer", ""),
        "baseline_answer": baseline.get("answer", ""),
        "baseline_chunks": baseline_chunks,
        "sources": sources,
        "iterations": agentic.get("iterations", 0),
        "previous_queries": agentic.get("previous_queries", []),
        "main_intent": agentic.get("main_intent", ""),
        "sub_questions": sub_questions,
        "sub_answers": sub_answers,
        "raw_chunks": raw_chunks,
        "routing_log": routing_log,
        "total_duration": 0,
    }


# ---------------------------------------------------------------------------
# SSE event stream reconstruction
# ---------------------------------------------------------------------------

_NODE_ORDER = [
    "decompose_question",
    "generate_query",
    "retrieve",
    "collect_contexts",
    "grade_sub_questions",
]

TOKEN_CHUNK_SIZE = 24


def build_replay_events(state: dict) -> list[dict]:
    """Reconstruct the SSE event sequence (node_start/node_end/token/complete).

    Mirrors the live stream shape: per query round emit
    decompose -> generate_query -> retrieve -> collect_contexts ->
    grade_sub_questions (-> rewrite_query between rounds), then
    synthesize_answer tokens, then complete.
    """
    events: list[dict] = []
    n_queries = len(state.get("previous_queries", []))

    for i in range(n_queries):
        if i == 0:
            events.append({"type": "node_start", "node": "decompose_question"})
            events.append({
                "type": "node_end",
                "node": "decompose_question",
                "duration": 0,
                "data": {
                    "sub_questions": state.get("sub_questions", []),
                    "main_intent": state.get("main_intent", ""),
                },
            })
        for node in _NODE_ORDER:
            events.append({"type": "node_start", "node": node})
            events.append({
                "type": "node_end",
                "node": node,
                "duration": 0,
                "data": {},
            })
        if not (i == n_queries - 1):
            events.append({"type": "node_start", "node": "rewrite_query"})
            events.append({
                "type": "node_end",
                "node": "rewrite_query",
                "duration": 0,
                "data": {},
            })

    events.append({"type": "node_start", "node": "synthesize_answer"})
    answer = state.get("answer", "")
    for j in range(0, len(answer), TOKEN_CHUNK_SIZE):
        events.append({"type": "token", "text": answer[j:j + TOKEN_CHUNK_SIZE]})
    events.append({
        "type": "node_end",
        "node": "synthesize_answer",
        "duration": 0,
        "data": {"answer": answer},
    })
    events.append({"type": "complete", "state": state})
    return events
