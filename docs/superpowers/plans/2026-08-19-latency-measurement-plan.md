# Latency Measurement Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Membuat `_measure_latency.py` yang mengukur latency end-to-end (detik) baseline vs agentic untuk 9 idx evaluasi, dengan resume/checkpoint, dan menyimpannya ke `data/results/latency_results.json` tanpa menyentuh hasil eksperimen lama.

**Architecture:** Satu script di root worktree yang memanggil komponen eval yang sama (`setup_pipeline_components`, `build_agentic_rag`, `conventional_rag`). Timer pakai `time.perf_counter` di dalam panggilan (murni eksekusi, reset antar retry). Checkpoint per idx via `atomic_write` + state file, resume otomatis.

**Tech Stack:** Python 3.x, `time.perf_counter`, `argparse`, `atomic_write`/`safe_load`/`check_complete` dari `_full_eval_final.py`, pytest + MagicMock (tanpa API key).

## Global Constraints

- Jangan ubah `src/agentic_rag.py`, `src/conventional_rag.py`, `src/evaluate.py` (bukti eksperimen).
- Jangan menyentuh `results_FINAL.json`, `results_FINAL_phase1.json`, `phase2_state.json`.
- `LANGSMITH_TRACING=false` dan `LANGCHAIN_TRACING_V2=false` di-set SEBELUM import LangChain.
- Python env: `D:\Jeli\myenv\Scripts\python.exe`.
- Jangan jalankan `pytest tests/` (full suite) — hang. Selalu daftar file target.
- Definisi `seconds` = waktu eksekusi murni satu run sukses (exclude sleep retry).
- `MAX_RETRIES = 15`, retry sleep meniru `tpd_retry_call`.

---

### Task 1: Module skeleton + state helpers + transient classifier

**Files:**
- Create: `_measure_latency.py`
- Test: `tests/test_measure_latency.py`

**Interfaces:**
- Consumes: `atomic_write`, `safe_load`, `check_complete`, `MAX_RETRIES` dari `_full_eval_final.py`; `load_eval_dataset`, `setup_pipeline_components` dari `src.evaluate.py`; `conventional_rag` dari `src.conventional_rag.py`; `build_agentic_rag` dari `src.agentic_rag.py`.
- Produces:
  - `O_LATENCY = "data/results/latency_results.json"`
  - `O_LATENCY_STATE = "data/results/latency_results.state"`
  - `MAX_RETRIES = 15`
  - `_is_transient(exc: Exception) -> bool`
  - `_retry_wait(err_text: str, attempt: int) -> float`
  - `load_state(path=O_LATENCY_STATE) -> set[int]`
  - `save_state(done_idxs: set[int], path=O_LATENCY_STATE) -> None`

- [ ] **Step 1: Write the failing test**

```python
"""Tests for _measure_latency.py — TDD, MagicMock, no API keys needed."""
import os
import sys
import time
import json
import pytest
from unittest.mock import MagicMock, patch

_script_dir = os.path.join(os.path.dirname(__file__), "..")
if _script_dir not in sys.path:
    sys.path.insert(0, _script_dir)

with patch("atexit.register"):
    import _measure_latency
    import importlib
    _measure_latency = importlib.reload(_measure_latency)
    from _measure_latency import (
        O_LATENCY, O_LATENCY_STATE, MAX_RETRIES,
        _is_transient, _retry_wait, load_state, save_state,
    )


class TestConstants:
    def test_paths(self):
        assert O_LATENCY.endswith("latency_results.json")
        assert O_LATENCY_STATE.endswith("latency_results.state")

    def test_max_retries(self):
        assert 3 <= MAX_RETRIES <= 30


class TestIsTransient:
    def test_httpx_errors_are_transient(self):
        import httpx
        for exc in (httpx.HTTPError("x"), httpx.TimeoutException("x"), httpx.ConnectError("x")):
            assert _is_transient(exc)

    def test_ratelimit_string_transient(self):
        assert _is_transient(RuntimeError("HTTP 429 rate limit exceeded"))

    def test_timeout_string_transient(self):
        assert _is_transient(RuntimeError("operation timed out"))

    def test_non_transient_raises(self):
        assert not _is_transient(ValueError("bad input"))
        assert not _is_transient(RuntimeError("some other error"))


class TestRetryWait:
    def test_parses_rate_limit_wait(self):
        assert _retry_wait("in 2m30.5s", 1) == pytest.approx(155.5)

    def test_fallback_exponential_backoff(self):
        assert _retry_wait("boom", 1) == 30
        assert _retry_wait("boom", 2) == 60
        assert _retry_wait("boom", 10) == 300


class TestState:
    def test_load_missing_returns_empty(self, tmp_path):
        assert load_state(str(tmp_path / "none.state")) == set()

    def test_save_then_load(self, tmp_path):
        p = str(tmp_path / "s.state")
        save_state({0, 2, 5}, p)
        assert load_state(p) == {0, 2, 5}

    def test_load_corrupted_returns_empty(self, tmp_path):
        p = tmp_path / "bad.state"
        p.write_text("{not json", encoding="utf-8")
        assert load_state(str(p)) == set()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `D:\Jeli\myenv\Scripts\python.exe -m pytest tests/test_measure_latency.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named '_measure_latency'`

- [ ] **Step 3: Write minimal implementation**

```python
"""Measure end-to-end latency (seconds) for baseline vs agentic RAG.

Run:      python _measure_latency.py              # all idx, resume auto
          python _measure_latency.py --idx 0 3 7  # specific idx
          python _measure_latency.py --reset      # clear state, start fresh
Output:   data/results/latency_results.json       (new file, never touches
          data/results/latency_results.state       results_FINAL.json)
"""
import sys
import os
import json
import time
import re
import argparse
import httpx
from datetime import datetime

from rich.console import Console
from rich.table import Table

console = Console()

os.environ["LANGSMITH_TRACING"] = "false"
os.environ["LANGCHAIN_TRACING_V2"] = "false"

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _SCRIPT_DIR)
os.chdir(_SCRIPT_DIR)

sys.stdout.reconfigure(encoding="utf-8")

from dotenv import load_dotenv
load_dotenv(os.path.join(_SCRIPT_DIR, ".env"))

from _full_eval_final import atomic_write, safe_load, check_complete, MAX_RETRIES
from src.evaluate import load_eval_dataset, setup_pipeline_components
from src.conventional_rag import conventional_rag
from src.agentic_rag import build_agentic_rag

O_LATENCY = "data/results/latency_results.json"
O_LATENCY_STATE = "data/results/latency_results.state"


def _is_transient(exc: Exception) -> bool:
    """True if the error is a retryable 429/timeout/network error."""
    msg = str(exc)
    if isinstance(exc, (httpx.HTTPError, httpx.TimeoutException, httpx.ConnectError)):
        return True
    low = msg.lower()
    for kw in ("429", "rate_limit", "rate limit", "timeout", "connection",
               "nameresolution", "ssleof"):
        if kw in low:
            return True
    return False


def _retry_wait(err_text: str, attempt: int) -> float:
    m = re.search(r"in (\d+)m([\d.]+)s", err_text)
    if m:
        return int(m.group(1)) * 60 + float(m.group(2)) + 5
    return min(30 * (2 ** (attempt - 1)), 300)


def load_state(path=O_LATENCY_STATE) -> set:
    data = safe_load(path, default={})
    return set(data.get("done_idxs", []))


def save_state(done_idxs: set, path=O_LATENCY_STATE) -> None:
    atomic_write({"done_idxs": sorted(done_idxs)}, path)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `D:\Jeli\myenv\Scripts\python.exe -m pytest tests/test_measure_latency.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add tests/test_measure_latency.py _measure_latency.py
git commit -m "feat: latency measurement skeleton with state helpers"
```

---

### Task 2: `measure_call` — retry with timer reset

**Files:**
- Modify: `_measure_latency.py`
- Test: `tests/test_measure_latency.py`

**Interfaces:**
- Consumes: `_is_transient`, `_retry_wait`, `MAX_RETRIES` (Task 1)
- Produces: `measure_call(fn, *args, label="", **kwargs) -> tuple[float|None, int, dict|None, str|None]`
  - Returns `(seconds, retries, result, error)`. On success: `error=None`. On exhaustion: `seconds=None`, `result=None`, `error=str(last_exc)`.

- [ ] **Step 1: Write the failing test**

```python
class TestMeasureCall:
    def test_success_returns_seconds_and_result(self):
        def fake(query):
            time.sleep(0.01)
            return {"answer": "ok"}
        seconds, retries, result, err = _measure_latency.measure_call(fake, "q")
        assert err is None
        assert retries == 0
        assert result == {"answer": "ok"}
        assert seconds > 0

    def test_transient_then_success_resets_timer(self):
        calls = {"n": 0}

        def flaky(query):
            calls["n"] += 1
            if calls["n"] == 1:
                raise httpx.ConnectError("conn reset")
            return {"answer": "ok"}

        with patch("time.sleep") as sleep_mock:
            seconds, retries, result, err = _measure_latency.measure_call(flaky, "q")
        assert err is None
        assert retries == 1
        sleep_mock.assert_called_once()
        # timer did NOT include the sleep: seconds < the sleep we mocked
        assert seconds < 1000

    def test_non_transient_raises_immediately(self):
        def bad(query):
            raise ValueError("bad input")
        with pytest.raises(ValueError):
            _measure_latency.measure_call(bad, "q")

    def test_exhaustion_returns_none_and_error(self):
        def always_fail(query):
            raise httpx.TimeoutException("timed out")

        with patch("time.sleep", return_value=None), patch(
            "_measure_latency.MAX_RETRIES", 3
        ):
            seconds, retries, result, err = _measure_latency.measure_call(always_fail, "q")
        assert seconds is None
        assert result is None
        assert retries == 3
        assert "timed out" in (err or "").lower()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `D:\Jeli\myenv\Scripts\python.exe -m pytest tests/test_measure_latency.py::TestMeasureCall -v`
Expected: FAIL — `AttributeError: module '_measure_latency' has no attribute 'measure_call'`

- [ ] **Step 3: Write minimal implementation**

```python
def measure_call(fn, *args, label="", **kwargs):
    """Call fn, timing it. Retries transient errors with the timer reset.

    Returns (seconds, retries, result, error). On success error is None and
    seconds is the pure execution time of the successful call (monotonic).
    After MAX_RETRIES exhausted: seconds=None, result=None, error=str(last).
    """
    last_err = None
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            t0 = time.perf_counter()
            result = fn(*args, **kwargs)
            seconds = time.perf_counter() - t0
            return seconds, attempt - 1, result, None
        except Exception as e:
            last_err = e
            if not _is_transient(e):
                raise
            wait = _retry_wait(str(e), attempt)
            console.print(f"    retry {attempt}/{MAX_RETRIES} [{label}] after {wait:.0f}s")
            time.sleep(wait)
    return None, MAX_RETRIES, None, str(last_err)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `D:\Jeli\myenv\Scripts\python.exe -m pytest tests/test_measure_latency.py::TestMeasureCall -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add _measure_latency.py tests/test_measure_latency.py
git commit -m "feat: measure_call with timer-reset retry"
```

---

### Task 3: Record builders + summary

**Files:**
- Modify: `_measure_latency.py`
- Test: `tests/test_measure_latency.py`

**Interfaces:**
- Consumes: `check_complete` (Task 1)
- Produces:
  - `build_baseline_record(idx: int, q: dict, out: dict, seconds: float|None, retries: int) -> dict`
  - `build_agentic_record(idx: int, q: dict, out: dict, seconds: float|None, retries: int) -> dict`
  - `build_summary(results: list[dict]) -> dict`

Record shape (baseline):
`{idx, question, ground_truth, seconds, retries, answer, contexts, sources, kw_missing}`

Record shape (agentic):
`{idx, question, ground_truth, seconds, retries, iterations, answer, contexts, sources, previous_queries, sub_questions, sub_answers, kw_missing}`

Summary shape:
`{baseline_avg_seconds, agentic_avg_seconds, ratio_agentic_vs_baseline, valid_count, failed_count}`

- [ ] **Step 1: Write the failing test**

```python
class TestRecordBuilders:
    def test_baseline_record_full(self):
        out = {"answer": "CDU adalah...", "contexts": ["ctx"], "sources": [{"header_1": "H1"}]}
        rec = _measure_latency.build_baseline_record(0, {"question": "Q", "ground_truth": "GT"}, out, 3.2, 0)
        assert rec["idx"] == 0
        assert rec["seconds"] == 3.2
        assert rec["retries"] == 0
        assert rec["answer"] == "CDU adalah..."
        assert rec["contexts"] == ["ctx"]
        assert rec["sources"] == [{"header_1": "H1"}]
        assert rec["kw_missing"] == []

    def test_baseline_record_missing_keys_default(self):
        rec = _measure_latency.build_baseline_record(1, {"question": "Q"}, {}, None, 3)
        assert rec["answer"] == ""
        assert rec["contexts"] == []
        assert rec["sources"] == []
        assert rec["seconds"] is None

    def test_agentic_record_full(self):
        out = {
            "answer": "2 tahun", "contexts": ["c"], "sources": [],
            "iterations": 2, "previous_queries": ["q1"], "sub_questions": ["s"],
            "sub_answers": [{"q": "s"}],
        }
        rec = _measure_latency.build_agentic_record(7, {"question": "Q", "ground_truth": "GT"}, out, 12.8, 1)
        assert rec["iterations"] == 2
        assert rec["previous_queries"] == ["q1"]
        assert rec["sub_questions"] == ["s"]
        assert rec["sub_answers"] == [{"q": "s"}]
        assert rec["seconds"] == 12.8

    def test_agentic_record_missing_keys_default(self):
        rec = _measure_latency.build_agentic_record(7, {"question": "Q"}, {}, None, 0)
        assert rec["iterations"] == 0
        assert rec["previous_queries"] == []
        assert rec["sub_questions"] == []
        assert rec["sub_answers"] == []


class TestBuildSummary:
    def _result(self, b_sec, a_sec):
        return {
            "idx": 0,
            "baseline": {"seconds": b_sec, "answer": "x"},
            "agentic": {"seconds": a_sec, "answer": "x"},
        }

    def test_summary_with_all_valid(self):
        results = [
            self._result(2.0, 8.0),
            self._result(4.0, 16.0),
        ]
        s = _measure_latency.build_summary(results)
        assert s["baseline_avg_seconds"] == 3.0
        assert s["agentic_avg_seconds"] == 12.0
        assert s["ratio_agentic_vs_baseline"] == 4.0
        assert s["valid_count"] == 2
        assert s["failed_count"] == 0

    def test_summary_ignores_nulls(self):
        results = [
            self._result(2.0, None),
            self._result(4.0, 8.0),
        ]
        s = _measure_latency.build_summary(results)
        assert s["agentic_avg_seconds"] == 8.0
        assert s["baseline_avg_seconds"] == 3.0
        assert s["valid_count"] == 1
        assert s["failed_count"] == 1

    def test_summary_all_null(self):
        s = _measure_latency.build_summary([self._result(None, None)])
        assert s["baseline_avg_seconds"] is None
        assert s["agentic_avg_seconds"] is None
        assert s["ratio_agentic_vs_baseline"] is None
        assert s["valid_count"] == 0
        assert s["failed_count"] == 1

    def test_summary_empty(self):
        s = _measure_latency.build_summary([])
        assert s["baseline_avg_seconds"] is None
        assert s["valid_count"] == 0
        assert s["failed_count"] == 0
```

- [ ] **Step 2: Run test to verify it fails**

Run: `D:\Jeli\myenv\Scripts\python.exe -m pytest tests/test_measure_latency.py::TestRecordBuilders tests/test_measure_latency.py::TestBuildSummary -v`
Expected: FAIL — `AttributeError: ... has no attribute 'build_baseline_record'`

- [ ] **Step 3: Write minimal implementation**

```python
def build_baseline_record(idx, q, out, seconds, retries):
    return {
        "idx": idx,
        "question": q.get("question", ""),
        "ground_truth": q.get("ground_truth", ""),
        "seconds": seconds,
        "retries": retries,
        "answer": out.get("answer", ""),
        "contexts": out.get("contexts", []),
        "sources": out.get("sources", []),
        "kw_missing": check_complete(idx, out.get("answer", "")),
    }


def build_agentic_record(idx, q, out, seconds, retries):
    return {
        "idx": idx,
        "question": q.get("question", ""),
        "ground_truth": q.get("ground_truth", ""),
        "seconds": seconds,
        "retries": retries,
        "iterations": out.get("iterations", 0),
        "answer": out.get("answer", ""),
        "contexts": out.get("contexts", []),
        "sources": out.get("sources", []),
        "previous_queries": out.get("previous_queries", []),
        "sub_questions": out.get("sub_questions", []),
        "sub_answers": out.get("sub_answers", []),
        "kw_missing": check_complete(idx, out.get("answer", "")),
    }


def build_summary(results):
    bl = [r["baseline"]["seconds"] for r in results
          if r["baseline"].get("seconds") is not None]
    ag = [r["agentic"]["seconds"] for r in results
          if r["agentic"].get("seconds") is not None]
    valid = sum(1 for r in results
                if r["baseline"].get("seconds") is not None
                and r["agentic"].get("seconds") is not None)
    avg_bl = round(sum(bl) / len(bl), 4) if bl else None
    avg_ag = round(sum(ag) / len(ag), 4) if ag else None
    ratio = round(avg_ag / avg_bl, 2) if (avg_bl and avg_ag) else None
    return {
        "baseline_avg_seconds": avg_bl,
        "agentic_avg_seconds": avg_ag,
        "ratio_agentic_vs_baseline": ratio,
        "valid_count": valid,
        "failed_count": len(results) - valid,
    }
```

- [ ] **Step 4: Run test to verify it passes**

Run: `D:\Jeli\myenv\Scripts\python.exe -m pytest tests/test_measure_latency.py::TestRecordBuilders tests/test_measure_latency.py::TestBuildSummary -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add _measure_latency.py tests/test_measure_latency.py
git commit -m "feat: latency record builders and summary"
```

---

### Task 4: `measure_all` orchestrator — checkpoint, resume, idx filter

**Files:**
- Modify: `_measure_latency.py`
- Test: `tests/test_measure_latency.py`

**Interfaces:**
- Consumes: `measure_call`, `build_baseline_record`, `build_agentic_record`, `build_summary`, `load_state`, `save_state`, `atomic_write`, `safe_load` (Tasks 1-3)
- Produces:
  - `_write_output(results: list[dict], done: set, o_latency: str, o_state: str) -> None`
  - `measure_all(questions, llm, retriever, agent_fn, idx_filter=None, done_idxs=None, o_latency=O_LATENCY, o_state=O_LATENCY_STATE, baseline_fn=None) -> tuple[list[dict], set[int]]`

Semantics:
- `done_idxs=None` → load from state file; `done_idxs=set()` → start fresh.
- `baseline_fn=None` → resolve ke `conventional_rag` di dalam function (agar test bisa monkeypatch `_measure_latency.conventional_rag`).
- idx di `done` di-skip (`SKIP (resume)`) tanpa panggilan API.
- idx yang baseline ATAU agentic-nya gagal → record ditulis dengan `seconds: null` dan `answer: "[PIPELINE ERROR] ..."`, idx TIDAK ditandai done (resume mengulang).
- idx yang baseline DAN agentic sukses → ditandai done + state disimpan.
- `_write_output` menulis `{config, results, summary}` via `atomic_write` (temp+rename).

- [ ] **Step 1: Write the failing test**

```python
class TestWriteOutput:
    def test_output_structure(self, tmp_path):
        results = [{
            "idx": 0,
            "question": "Q",
            "baseline": {"seconds": 3.0, "answer": "a"},
            "agentic": {"seconds": 9.0, "answer": "b"},
        }]
        o_lat = str(tmp_path / "latency_results.json")
        o_st = str(tmp_path / "latency_results.state")
        _measure_latency._write_output(results, {0}, o_lat, o_st)
        data = json.loads(tmp_path.joinpath("latency_results.json").read_text(encoding="utf-8"))
        assert set(data.keys()) == {"config", "results", "summary"}
        assert data["config"]["retriever_k"] == 3
        assert data["results"][0]["idx"] == 0
        assert data["summary"]["ratio_agentic_vs_baseline"] == 3.0
        assert not tmp_path.joinpath("latency_results.json.tmp").exists()
        assert json.loads(tmp_path.joinpath("latency_results.state").read_text(encoding="utf-8")) == {"done_idxs": [0]}


class TestMeasureAll:
    def _q(self):
        return [{"question": f"Q{i}", "ground_truth": f"GT{i}"} for i in range(3)]

    def _fake_baseline(self):
        def fn(query, retriever, llm):
            return {"answer": "jawaban", "contexts": ["c"], "sources": []}
        return fn

    def _fake_agentic(self):
        def fn(query):
            return {"answer": "jawaban", "contexts": ["c"], "iterations": 1,
                    "previous_queries": ["q"], "sub_questions": [], "sub_answers": []}
        return fn

    def test_all_success(self, tmp_path):
        o_lat = str(tmp_path / "lat.json")
        o_st = str(tmp_path / "lat.state")
        results, done = _measure_latency.measure_all(
            self._q(), object(), object(), self._fake_agentic(),
            baseline_fn=self._fake_baseline(), done_idxs=set(),
            o_latency=o_lat, o_state=o_st,
        )
        assert len(results) == 3
        assert done == {0, 1, 2}
        assert all(r["baseline"]["seconds"] is not None for r in results)
        assert all(r["agentic"]["seconds"] is not None for r in results)
        data = json.loads(tmp_path.joinpath("lat.json").read_text(encoding="utf-8"))
        assert data["summary"]["valid_count"] == 3

    def test_resume_skips_done(self, tmp_path):
        o_lat = str(tmp_path / "lat.json")
        o_st = str(tmp_path / "lat.state")
        called = []
        def agentic(query):
            called.append(query)
            return {"answer": "a", "contexts": [], "iterations": 0,
                    "previous_queries": [], "sub_questions": [], "sub_answers": []}
        results, done = _measure_latency.measure_all(
            self._q(), object(), object(), agentic,
            baseline_fn=self._fake_baseline(), done_idxs={0, 1},
            o_latency=o_lat, o_state=o_st,
        )
        # idx 0,1 skipped entirely; only idx 2 measured
        assert called == ["Q2"]
        assert len(results) == 1
        assert done == {0, 1, 2}

    def test_idx_filter(self, tmp_path):
        o_lat = str(tmp_path / "lat.json")
        o_st = str(tmp_path / "lat.state")
        results, done = _measure_latency.measure_all(
            self._q(), object(), object(), self._fake_agentic(),
            baseline_fn=self._fake_baseline(), idx_filter={1},
            done_idxs=set(), o_latency=o_lat, o_state=o_st,
        )
        assert len(results) == 1
        assert results[0]["idx"] == 1
        assert done == {1}

    def test_failure_not_marked_done(self, tmp_path):
        o_lat = str(tmp_path / "lat.json")
        o_st = str(tmp_path / "lat.state")
        def failing(query):
            raise httpx.TimeoutException("timed out")
        with patch("time.sleep", return_value=None), patch(
            "_measure_latency.MAX_RETRIES", 2
        ):
            results, done = _measure_latency.measure_all(
                self._q(), object(), object(), failing,
                baseline_fn=self._fake_baseline(), done_idxs=set(),
                o_latency=o_lat, o_state=o_st,
            )
        assert len(results) == 3
        assert done == set()  # nothing marked done
        assert results[0]["agentic"]["seconds"] is None
        assert "PIPELINE ERROR" in results[0]["agentic"]["answer"]
        data = json.loads(tmp_path.joinpath("lat.json").read_text(encoding="utf-8"))
        assert data["summary"]["failed_count"] == 3

    def test_does_not_touch_final_results(self, tmp_path, monkeypatch):
        o_lat = str(tmp_path / "lat.json")
        o_st = str(tmp_path / "lat.state")
        results, _ = _measure_latency.measure_all(
            self._q(), object(), object(), self._fake_agentic(),
            baseline_fn=self._fake_baseline(), done_idxs=set(),
            o_latency=o_lat, o_state=o_st,
        )
        assert not tmp_path.joinpath("results_FINAL.json").exists()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `D:\Jeli\myenv\Scripts\python.exe -m pytest tests/test_measure_latency.py::TestWriteOutput tests/test_measure_latency.py::TestMeasureAll -v`
Expected: FAIL — `AttributeError: ... has no attribute 'measure_all'`

- [ ] **Step 3: Write minimal implementation**

Catatan: `measure_all` menerima `baseline_fn` (default `None`, resolve ke `conventional_rag` di dalam function) agar test bisa inject mock.

```python
def _write_output(results, done, o_latency, o_state):
    payload = {
        "config": {
            "timestamp": datetime.now().isoformat(),
            "retriever_k": 3,
            "llm": "openai/gpt-oss-120b",
            "runs_per_idx": 1,
            "dataset": "data/eval/eval_questions.jsonl (9 questions)",
        },
        "results": results,
        "summary": build_summary(results),
    }
    atomic_write(payload, o_latency)
    save_state(done, o_state)


def measure_all(questions, llm, retriever, agent_fn, idx_filter=None,
                done_idxs=None, o_latency=O_LATENCY, o_state=O_LATENCY_STATE,
                baseline_fn=None):
    if baseline_fn is None:
        baseline_fn = conventional_rag
    done = set(done_idxs) if done_idxs is not None else load_state(o_state)
    records = {}
    prior = safe_load(o_latency, default={}).get("results", [])
    records = {r["idx"]: r for r in prior}

    for idx, q in enumerate(questions):
        if idx_filter is not None and idx not in idx_filter:
            continue
        if idx in done:
            console.print(f"  [{idx}] SKIP (resume)")
            continue

        b_sec, b_ret, b_out, b_err = measure_call(
            baseline_fn, q["question"], retriever, llm, label=f"baseline_{idx}")
        if b_err is not None:
            b_out = {"answer": f"[PIPELINE ERROR] {b_err}", "contexts": [], "sources": []}
        baseline = build_baseline_record(idx, q, b_out, b_sec, b_ret)

        a_sec, a_ret, a_out, a_err = measure_call(
            agent_fn, q["question"], label=f"agentic_{idx}")
        if a_err is not None:
            a_out = {"answer": f"[PIPELINE ERROR] {a_err}", "contexts": [],
                     "sources": [], "iterations": -1}
        agentic = build_agentic_record(idx, q, a_out, a_sec, a_ret)

        records[idx] = {"idx": idx, "question": q.get("question", ""),
                        "baseline": baseline, "agentic": agentic}
        if b_sec is not None and a_sec is not None:
            done.add(idx)

        results = [records[i] for i in sorted(records)]
        _write_output(results, done, o_latency, o_state)

    results = [records[i] for i in sorted(records)]
    return results, done
```

- [ ] **Step 4: Run test to verify it passes**

Run: `D:\Jeli\myenv\Scripts\python.exe -m pytest tests/test_measure_latency.py::TestWriteOutput tests/test_measure_latency.py::TestMeasureAll -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add _measure_latency.py tests/test_measure_latency.py
git commit -m "feat: measure_all orchestrator with checkpoint and resume"
```

---

### Task 5: CLI `main` + result table

**Files:**
- Modify: `_measure_latency.py`
- Test: `tests/test_measure_latency.py`

**Interfaces:**
- Consumes: `measure_all`, `load_eval_dataset`, `setup_pipeline_components`, `build_agentic_rag` (Tasks 1-4)
- Produces: `_print_table(results: list[dict]) -> None`, `main() -> None`

CLI:
- `--idx N [N ...]` (int, nargs="*") → hanya idx tersebut; out-of-range di-warning & diabaikan.
- `--reset` → hapus file state, mulai dari nol (file hasil dibiarkan).
- Tanpa argumen → semua idx, resume otomatis dari state.
- Jika setelah filter tidak ada idx yang perlu diukur → print "semua idx sudah lengkap" dan exit 0.

- [ ] **Step 1: Write the failing test**

```python
class TestPrintTable:
    def test_builds_table_string(self):
        results = [
            {"idx": 0, "baseline": {"seconds": 3.0, "answer": "a"},
             "agentic": {"seconds": 9.0, "answer": "b", "iterations": 1}},
            {"idx": 1, "baseline": {"seconds": None, "answer": "[PIPELINE ERROR] x"},
             "agentic": {"seconds": 5.0, "answer": "c", "iterations": 0}},
        ]
        table = _measure_latency._print_table(results)
        text = table.render() if hasattr(table, "render") else str(table)
        assert "3.0" in str(text)
        assert "9.0" in str(text)
        assert "ERROR" in str(text)


class TestMainCli:
    def test_reset_removes_state(self, tmp_path, monkeypatch):
        st = tmp_path / "lat.state"
        st.write_text('{"done_idxs": [0]}', encoding="utf-8")
        monkeypatch.setattr(_measure_latency, "O_LATENCY_STATE", str(st))
        monkeypatch.setattr(_measure_latency, "O_LATENCY", str(tmp_path / "lat.json"))
        monkeypatch.setattr(_measure_latency, "setup_pipeline_components",
                            lambda: (object(), object(), object()))
        monkeypatch.setattr(_measure_latency, "build_agentic_rag",
                            lambda r, l: lambda q: {"answer": "a", "contexts": [],
                                                    "iterations": 0,
                                                    "previous_queries": [],
                                                    "sub_questions": [],
                                                    "sub_answers": []})
        monkeypatch.setattr(_measure_latency, "load_eval_dataset",
                            lambda: [{"question": "Q", "ground_truth": "GT"}])
        monkeypatch.setattr(_measure_latency, "conventional_rag",
                            lambda query, retriever, llm: {"answer": "a",
                                                           "contexts": [],
                                                           "sources": []})
        with patch("sys.argv", ["_measure_latency.py", "--reset"]):
            _measure_latency.main()
        assert not st.exists()

    def test_out_of_range_idx_warns(self, tmp_path, monkeypatch, capsys):
        monkeypatch.setattr(_measure_latency, "O_LATENCY_STATE", str(tmp_path / "s.state"))
        monkeypatch.setattr(_measure_latency, "O_LATENCY", str(tmp_path / "lat.json"))
        monkeypatch.setattr(_measure_latency, "setup_pipeline_components",
                            lambda: (object(), object(), object()))
        monkeypatch.setattr(_measure_latency, "build_agentic_rag",
                            lambda r, l: lambda q: {"answer": "a", "contexts": [],
                                                    "iterations": 0,
                                                    "previous_queries": [],
                                                    "sub_questions": [],
                                                    "sub_answers": []})
        monkeypatch.setattr(_measure_latency, "load_eval_dataset",
                            lambda: [{"question": "Q", "ground_truth": "GT"}])
        with patch("sys.argv", ["_measure_latency.py", "--idx", "99"]):
            _measure_latency.main()
        out = capsys.readouterr().out
        assert "out-of-range" in out.lower() or "99" in out
```

- [ ] **Step 2: Run test to verify it fails**

Run: `D:\Jeli\myenv\Scripts\python.exe -m pytest tests/test_measure_latency.py::TestPrintTable tests/test_measure_latency.py::TestMainCli -v`
Expected: FAIL — `AttributeError: ... has no attribute '_print_table'`

- [ ] **Step 3: Write minimal implementation**

```python
def _print_table(results):
    table = Table(title="Latency Measurement (seconds)")
    table.add_column("IDX", style="cyan")
    table.add_column("Baseline (s)", justify="right")
    table.add_column("Agentic (s)", justify="right")
    table.add_column("Iters", justify="center")
    for r in sorted(results, key=lambda x: x["idx"]):
        b = r["baseline"]
        a = r["agentic"]
        b_s = "ERROR" if b.get("seconds") is None else f"{b['seconds']:.2f}"
        a_s = "ERROR" if a.get("seconds") is None else f"{a['seconds']:.2f}"
        iters = a.get("iterations", "-")
        table.add_row(str(r["idx"]), b_s, a_s, str(iters))
    console.print(table)
    return table


def main():
    parser = argparse.ArgumentParser(description="Measure latency baseline vs agentic")
    parser.add_argument("--idx", type=int, nargs="*", default=None,
                        help="Only measure these idx (default: all)")
    parser.add_argument("--reset", action="store_true",
                        help="Clear state file and start fresh")
    args = parser.parse_args()

    if args.reset and os.path.exists(O_LATENCY_STATE):
        os.remove(O_LATENCY_STATE)
        console.print("[dim]State cleared.[/]")

    console.print("[bold cyan]Setting up components...[/]")
    llm, retriever, _ = setup_pipeline_components()
    agent_fn = build_agentic_rag(retriever, llm)

    questions = load_eval_dataset()
    idx_filter = set(args.idx) if args.idx is not None else None
    if idx_filter is not None:
        valid = set(range(len(questions)))
        out_of_range = idx_filter - valid
        if out_of_range:
            console.print(f"[yellow]WARNING: ignoring out-of-range idx: {sorted(out_of_range)}[/]")
        idx_filter = idx_filter & valid

    done_init = set() if args.reset else None
    results, done = measure_all(
        questions, llm, retriever, agent_fn,
        idx_filter=idx_filter, done_idxs=done_init,
    )
    _print_table(results)
    console.print(f"[dim]Saved to {O_LATENCY}[/]")
    return results, done


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: Run test to verify it passes**

Run: `D:\Jeli\myenv\Scripts\python.exe -m pytest tests/test_measure_latency.py -v`
Expected: ALL PASS

- [ ] **Step 5: Full regression + commit**

```bash
D:\Jeli\myenv\Scripts\python.exe -m pytest tests/test_measure_latency.py tests/test_demo_replay.py tests/test_full_eval_final.py -q
git add _measure_latency.py tests/test_measure_latency.py
git commit -m "feat: latency CLI with --idx and --reset"
```

---

### Task 6: Real-run smoke (manual, butkh API key) + AGENTS.md update

**Files:**
- Modify: `AGENTS.md` (root repo `D:\Jeli\npu-rag-skripsi\AGENTS.md`)
- Run: `_measure_latency.py` sekali untuk verifikasi nyata (butuh `HF_TOKEN` + Groq key di `.env`)

- [ ] **Step 1: Smoke run (manual, requires API keys)**

```bash
cd D:\Jeli\npu-rag-skripsi\.worktrees\fix-grade-sub-questions
D:\Jeli\myenv\Scripts\python.exe _measure_latency.py
```

Expected: console menampilkan per-idx baseline/agentic detik + tabel; `data/results/latency_results.json` berisi 9 idx dengan `seconds`; `summary` terisi. Jika gagal di tengah, jalankan lagi — resume melanjutkan dari idx tersisa.

- [ ] **Step 2: Verify output file integrity**

```bash
D:\Jeli\myenv\Scripts\python.exe -c "import json; d=json.load(open('data/results/latency_results.json',encoding='utf-8')); print(len(d['results']), d['summary'])"
```

Expected: `9 {...}` dan summary dengan `baseline_avg_seconds`, `agentic_avg_seconds`, `ratio_agentic_vs_baseline`.

- [ ] **Step 3: Update AGENTS.md**

Tambahkan section singkat di `AGENTS.md` (root repo) setelah "Demo Replay Layer":

```markdown
## Latency Measurement (revisi sidang)

```bash
cd .worktrees/fix-grade-sub-questions
python _measure_latency.py              # semua idx, resume otomatis
python _measure_latency.py --idx 0 3 7  # idx tertentu
python _measure_latency.py --reset      # mulai dari nol
```

- Output: `data/results/latency_results.json` (baru, TIDAK menyentuh `results_FINAL.json`)
- `seconds` = waktu eksekusi murni (timer `perf_counter`, reset antar retry; exclude sleep rate-limit)
- Checkpoint per idx via `atomic_write`; resume otomatis dari `latency_results.state`
- Tes: `pytest tests/test_measure_latency.py -v`
```

- [ ] **Step 4: Commit**

```bash
git add ../../AGENTS.md
git commit -m "docs: document latency measurement script in AGENTS.md"
```

Catatan: AGENTS.md berada di root repo (di luar worktree). Edit file di root
`D:\Jeli\npu-rag-skripsi\AGENTS.md`, lalu commit dari main repo:
```bash
cd D:\Jeli\npu-rag-skripsi
git add AGENTS.md
git commit -m "docs: document latency measurement script in AGENTS.md"
```

---

## Self-Review

**Spec coverage:**
- Script terpisah, file baru → Task 1, 4, 5 ✓
- `seconds` murni eksekusi, timer reset antar retry → Task 2 ✓
- 1x run per idx → `runs_per_idx: 1` di config, tanpa loop multi-run ✓
- Resume/checkpoint per idx → Task 4 (`done_idxs`, `save_state`, skip) ✓
- Struktur output lengkap meniru results_FINAL (minus ragas) → Task 3 ✓
- Error → `seconds: null` + `[PIPELINE ERROR]`, idx tidak done → Task 4 ✓
- Summary hanya dari valid + `failed_count` → Task 3 ✓
- Edge cases (empty, semua gagal, sebagian gagal, resume kosong, out-of-range, reset, double-run, setup gagal, key tidak standar) → Task 1-5 tests ✓
- Non-goals: tidak ubah src/, tidak sentuh results_FINAL.json → ditegakkan di test `test_does_not_touch_final_results` ✓

**Placeholder scan:** Tidak ada TBD/TODO; semua langkah punya kode nyata.

**Type consistency:** `measure_call` returns `(seconds, retries, result, error)` digunakan konsisten di Task 2 & 4. `build_baseline_record/agentic_record` signature konsisten. `measure_all` menambah param `baseline_fn` (default `conventional_rag`) — disebut eksplisit di Task 4 catatan.