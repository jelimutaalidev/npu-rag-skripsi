"""Tests for demo/replay.py — reconstructs recorded eval results as demo state.

These tests are pure (no API keys, no FastAPI/LangChain imports): they feed
real-recorded-shaped dicts and verify the reconstructed final_state + SSE events.
"""
import json
import os

import pytest

from demo.replay import (
    build_chunk_index,
    build_final_state,
    build_raw_chunks,
    build_replay_events,
    build_routing_log,
    build_sources,
    build_sub_answers,
    find_recorded,
    load_recorded,
)

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data", "results")

# ---------------------------------------------------------------------------
# Fixtures — shaped exactly like results_FINAL.json / results_FINAL_phase1.json
# ---------------------------------------------------------------------------

AGENTIC_IDX7 = {
    "idx": 7,
    "question": "Apabila seorang mahasiswa alih jenjang dari D3 ke S1 ingin mengikuti "
    "Study Completion Program (SCP) MBKM Mandiri jalur Internship, berapa tahun minimal "
    "ia wajib berkuliah di kampus ini dan berapa total konversi SKS maksimal yang akan ia "
    "dapatkan dari SCP tersebut?",
    "ground_truth": "Mahasiswa alih jenjang diwajibkan untuk berkuliah minimal selama 2 tahun "
    "atau 4 semester. Total kredit konversi maksimal yang diakui dari program SCP adalah "
    "sebanyak 30 SKS yang dikonversi selama dua semester.",
    "answer": "**1. Tahun minimal yang wajib ditempuh**\nMahasiswa alih jenjang diwajibkan "
    "berkuliah minimal **2 tahun (4 semester)**.",
    "contexts": [
        "MBKM NPU - Study Completion Program (SCP) merupakan program MBKM\n\n"
        "### 3.7.1 MBKM MANDIRI - STUDY COMPLETION PROGRAM (SCP)\nMerdeka Belajar",
        "**PINDAH PROGRAM STUDI, ALIH JENJANG**\n### 2.5.1 PINDAH PROGRAM STUDI\n"
        "Mahasiswa Universitas Nusa Putra\n\n"
        "MBKM NPU - Study Completion Program (SCP) merupakan program MBKM",
    ],
    "iterations": 1,
    "previous_queries": [
        "Study Completion Program MBKM Mandiri jalur Internship mahasiswa alih jenjang D3 ke S1",
        "alih jenjang D3 ke S1 minimal tahun berkuliah kampus Nusa Putra MBKM SCP",
    ],
    "sub_questions": [
        "Berapa tahun minimal mahasiswa alih jenjang D3 ke S1 wajib berkuliah?",
        "Berapa total konversi SKS maksimal yang dapat diperoleh dari SCP?",
    ],
}

BASELINE_IDX7 = {
    "idx": 7,
    "question": AGENTIC_IDX7["question"],
    "ground_truth": AGENTIC_IDX7["ground_truth"],
    "answer": "Baseline: SCP memberikan 30 SKS.",
    "contexts": [
        "MBKM NPU - Study Completion Program (SCP) merupakan program MBKM",
        "Some related MBKM programs implemented by the government",
        "### 4.7 INDEPENDENT LEARNING INDEPENDENT CAMPUS",
    ],
    "sources": [
        {"header_1": "MATA KULIAH PILIHAN", "header_2": "2.7.2 STUDY COMPLETION PROGRAM", "header_3": None},
        {"header_1": "MATA KULIAH PILIHAN", "header_2": "2.7.1 MK CHOICE MBKM-FLAGSHIP", "header_3": None},
        {"header_1": "4.7 INDEPENDENT LEARNING INDEPENDENT CAMPUS", "header_2": None, "header_3": None},
    ],
}

PHASE1_RUN_IDX7 = {
    "idx": 7,
    "question": AGENTIC_IDX7["question"],
    "answer": AGENTIC_IDX7["answer"],
    "contexts": AGENTIC_IDX7["contexts"],
    "iterations": 1,
    "previous_queries": AGENTIC_IDX7["previous_queries"],
    "sub_questions": AGENTIC_IDX7["sub_questions"],
    "sub_answers": [
        {"sub_q": AGENTIC_IDX7["sub_questions"][0], "found": True},
        {"sub_q": AGENTIC_IDX7["sub_questions"][1], "found": True},
    ],
}

# ChromaDB document index shaped like vs.get(include=["documents", "metadatas"])
CHROMA_GET = {
    "ids": ["a", "b", "c", "d", "e"],
    "documents": [
        "MBKM NPU - Study Completion Program (SCP) merupakan program MBKM",
        "### 3.7.1 MBKM MANDIRI - STUDY COMPLETION PROGRAM (SCP)\nMerdeka Belajar",
        "**PINDAH PROGRAM STUDI, ALIH JENJANG**\n### 2.5.1 PINDAH PROGRAM STUDI\nMahasiswa Universitas Nusa Putra",
        "Some related MBKM programs implemented by the government",
        "### 4.7 INDEPENDENT LEARNING INDEPENDENT CAMPUS",
    ],
    "metadatas": [
        {"Header 1": "MATA KULIAH PILIHAN", "Header 2": "2.7.2 STUDY COMPLETION PROGRAM"},
        {"Header 1": "MATA KULIAH PILIHAN", "Header 2": "3.7.1 MBKM MANDIRI - STUDY COMPLETION PROGRAM (SCP)"},
        {"Header 1": "2.2.8 PERBAIKAN NILAI", "Header 2": "2.5 CHANGING STUDY PROGRAMS"},
        {"Header 1": "MATA KULIAH PILIHAN", "Header 2": "2.7.1 MK CHOICE MBKM-FLAGSHIP KEMENDIKBUD"},
        {"Header 1": "4.7 INDEPENDENT LEARNING INDEPENDENT CAMPUS", "Header 2": None},
    ],
}


@pytest.fixture
def recorded(tmp_path):
    results_path = tmp_path / "results_FINAL.json"
    results_path.write_text(json.dumps({
        "agentic": {"questions": [AGENTIC_IDX7]},
        "baseline": {"questions": [BASELINE_IDX7]},
    }, ensure_ascii=False), encoding="utf-8")
    phase1_path = tmp_path / "results_FINAL_phase1.json"
    phase1_path.write_text(json.dumps({
        "agentic_runs": [PHASE1_RUN_IDX7],
        "run_map": {"7": [0, 1]},
    }, ensure_ascii=False), encoding="utf-8")
    return load_recorded(str(results_path), str(phase1_path))


@pytest.fixture
def chunk_index():
    return build_chunk_index(CHROMA_GET)


# ---------------------------------------------------------------------------
# load_recorded / find_recorded
# ---------------------------------------------------------------------------

def test_load_recorded_returns_both_agentic_and_baseline(recorded):
    entry = find_recorded(recorded, AGENTIC_IDX7["question"])
    assert entry is not None
    assert entry["agentic"]["idx"] == 7
    assert entry["baseline"]["answer"] == "Baseline: SCP memberikan 30 SKS."
    assert entry["phase1"]["sub_answers"][0]["found"] is True


def test_find_recorded_unknown_question_returns_none(recorded):
    assert find_recorded(recorded, "Pertanyaan yang tidak pernah ditanyakan?") is None


def test_find_recorded_empty_recorded_returns_none():
    assert find_recorded({}, "apa saja?") is None


# ---------------------------------------------------------------------------
# build_raw_chunks — reconstruct chunk list + headers from recorded contexts
# ---------------------------------------------------------------------------

def test_build_raw_chunks_reconstructs_chunks_with_headers(chunk_index):
    chunks = build_raw_chunks(AGENTIC_IDX7["contexts"], chunk_index)
    # context[0] splits into 2 docs, context[1] into 2 docs (SCP doc repeats) -> 3 unique
    assert len(chunks) == 3
    headers = [(c["header_1"], c["header_2"]) for c in chunks]
    assert ("MATA KULIAH PILIHAN", "2.7.2 STUDY COMPLETION PROGRAM") in headers
    assert ("MATA KULIAH PILIHAN", "3.7.1 MBKM MANDIRI - STUDY COMPLETION PROGRAM (SCP)") in headers
    assert ("2.2.8 PERBAIKAN NILAI", "2.5 CHANGING STUDY PROGRAMS") in headers


def test_build_raw_chunks_empty_contexts(chunk_index):
    assert build_raw_chunks([], chunk_index) == []


def test_build_sources_dedupes_by_headers(chunk_index):
    chunks = build_raw_chunks(AGENTIC_IDX7["contexts"], chunk_index)
    sources = build_sources(chunks)
    keys = [(s["header_1"], s["header_2"]) for s in sources]
    assert len(keys) == len(set(keys))
    assert len(sources) == 3


# ---------------------------------------------------------------------------
# build_routing_log
# ---------------------------------------------------------------------------

def test_routing_log_with_rewrite_iteration():
    log = build_routing_log(
        iterations=1,
        n_queries=2,
        total_sub=2,
        found_final=2,
    )
    assert log[0] == {
        "from": "grade_sub_questions",
        "to": "rewrite_query",
        "reason": "Sub-questions found: 0/2",
        "iteration": 0,
    }
    assert log[1]["from"] == "rewrite_query"
    assert log[1]["to"] == "generate_query"
    assert log[1]["iteration"] == 1
    assert log[2] == {
        "from": "grade_sub_questions",
        "to": "synthesize_answer",
        "reason": "Sub-questions found: 2/2",
        "iteration": 1,
    }


def test_routing_log_no_rewrite_single_query():
    log = build_routing_log(iterations=0, n_queries=1, total_sub=2, found_final=2)
    assert len(log) == 1
    assert log[0] == {
        "from": "grade_sub_questions",
        "to": "synthesize_answer",
        "reason": "Sub-questions found: 2/2",
        "iteration": 0,
    }


# ---------------------------------------------------------------------------
# build_sub_answers
# ---------------------------------------------------------------------------

def test_build_sub_answers_uses_phase1_found_flags():
    subs = build_sub_answers(AGENTIC_IDX7["sub_questions"], PHASE1_RUN_IDX7["sub_answers"])
    assert len(subs) == 2
    assert all(s["found"] is True for s in subs)
    for s in subs:
        assert "reasoning" in s
        assert s["sub_q"].startswith("Berapa")


def test_build_sub_answers_partial_found():
    sub_answers = [
        {"sub_q": "q1", "found": True},
        {"sub_q": "q2", "found": False},
    ]
    subs = build_sub_answers(["q1", "q2"], sub_answers)
    assert [s["found"] for s in subs] == [True, False]


# ---------------------------------------------------------------------------
# build_final_state — the complete payload the frontend renders
# ---------------------------------------------------------------------------

def test_build_final_state_has_all_frontend_keys(recorded, chunk_index):
    entry = find_recorded(recorded, AGENTIC_IDX7["question"])
    state = build_final_state(entry, chunk_index)
    expected = {
        "answer", "baseline_answer", "baseline_chunks", "sources",
        "iterations", "previous_queries", "main_intent", "sub_questions",
        "sub_answers", "raw_chunks", "routing_log", "total_duration",
    }
    assert expected.issubset(set(state.keys()))
    assert state["answer"] == AGENTIC_IDX7["answer"]
    assert state["iterations"] == 1
    assert state["previous_queries"] == AGENTIC_IDX7["previous_queries"]
    assert state["total_duration"] == 0


def test_build_final_state_baseline_chunks_have_headers(recorded, chunk_index):
    entry = find_recorded(recorded, AGENTIC_IDX7["question"])
    state = build_final_state(entry, chunk_index)
    assert state["baseline_answer"] == "Baseline: SCP memberikan 30 SKS."
    assert len(state["baseline_chunks"]) == 3
    assert state["baseline_chunks"][0]["header_1"] == "MATA KULIAH PILIHAN"
    assert state["baseline_chunks"][0]["header_2"] == "2.7.2 STUDY COMPLETION PROGRAM"


def test_build_final_state_sources_match_raw_chunks(recorded, chunk_index):
    entry = find_recorded(recorded, AGENTIC_IDX7["question"])
    state = build_final_state(entry, chunk_index)
    src_keys = {(s["header_1"], s["header_2"]) for s in state["sources"]}
    chunk_keys = {(c["header_1"], c["header_2"]) for c in state["raw_chunks"]}
    assert src_keys == chunk_keys


# ---------------------------------------------------------------------------
# build_replay_events — SSE events for the frontend
# ---------------------------------------------------------------------------

def test_replay_events_node_sequence(recorded, chunk_index):
    entry = find_recorded(recorded, AGENTIC_IDX7["question"])
    state = build_final_state(entry, chunk_index)
    events = build_replay_events(state)
    nodes = [e["node"] for e in events if e["type"] == "node_start"]
    assert nodes[0] == "decompose_question"
    assert nodes[-1] == "synthesize_answer"
    assert "rewrite_query" in nodes
    assert nodes.count("grade_sub_questions") == 2  # once per query round
    assert events[-1]["type"] == "complete"
    assert events[-1]["state"] == state


def test_replay_events_tokens_join_to_answer(recorded, chunk_index):
    entry = find_recorded(recorded, AGENTIC_IDX7["question"])
    state = build_final_state(entry, chunk_index)
    events = build_replay_events(state)
    tokens = "".join(e["text"] for e in events if e["type"] == "token")
    assert tokens == state["answer"]


def test_replay_events_no_rewrite_for_single_query():
    state = {
        "answer": "jawaban",
        "iterations": 0,
        "previous_queries": ["q1"],
        "sub_questions": [],
        "sub_answers": [],
        "routing_log": [{
            "from": "grade_sub_questions",
            "to": "synthesize_answer",
            "reason": "Sub-questions found: 0/0",
            "iteration": 0,
        }],
        "baseline_answer": "",
        "baseline_chunks": [],
        "sources": [],
        "raw_chunks": [],
        "main_intent": "",
        "total_duration": 0,
    }
    events = build_replay_events(state)
    nodes = [e["node"] for e in events if e["type"] == "node_start"]
    assert "rewrite_query" not in nodes
    assert nodes.count("grade_sub_questions") == 1


# ---------------------------------------------------------------------------
# build_chunk_index
# ---------------------------------------------------------------------------

def test_build_chunk_index_maps_content_to_metadata():
    idx = build_chunk_index(CHROMA_GET)
    doc0 = CHROMA_GET["documents"][0]
    assert idx[doc0]["header_1"] == "MATA KULIAH PILIHAN"
    assert idx[doc0]["header_2"] == "2.7.2 STUDY COMPLETION PROGRAM"


def test_build_chunk_index_ignores_empty_documents():
    get = {
        "ids": ["x", "y"],
        "documents": ["", "some content"],
        "metadatas": [{"Header 1": "A"}, {"Header 1": "B"}],
    }
    idx = build_chunk_index(get)
    assert len(idx) == 1


def test_real_recorded_files_load(tmp_path):
    """Guard: the real results files must be loadable by load_recorded."""
    results_path = os.path.join(DATA, "results_FINAL.json")
    phase1_path = os.path.join(DATA, "results_FINAL_phase1.json")
    if not os.path.exists(results_path):
        pytest.skip("results_FINAL.json not present")
    recorded = load_recorded(results_path, phase1_path if os.path.exists(phase1_path) else None)
    entry = find_recorded(recorded, AGENTIC_IDX7["question"])
    assert entry is not None
    assert entry["agentic"]["iterations"] == 1
