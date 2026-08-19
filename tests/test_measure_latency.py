"""Tests for _measure_latency.py — TDD, MagicMock, no API keys needed."""
import os
import sys
import time
import json
import httpx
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


class TestUnthrottledLlm:
    def test_builds_chatgroq_without_rate_limiter(self, monkeypatch):
        captured = {}
        class FakeChatGroq:
            def __init__(self, **kwargs):
                captured.update(kwargs)
        monkeypatch.setattr(_measure_latency, "ChatGroq", FakeChatGroq)
        llm = _measure_latency._build_unthrottled_llm()
        assert isinstance(llm, FakeChatGroq)
        assert captured.get("rate_limiter") is None
        assert captured.get("model") == "openai/gpt-oss-120b"

    def test_default_model_is_openai_gpt_oss_120b(self):
        assert _measure_latency.LLM_MODEL == "openai/gpt-oss-120b"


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

        # Real, measurable sleep: if t0 wrongly wrapped the retry sleep, seconds
        # would be ~0.2 and this assertion would fail.
        real_sleep = time.sleep
        with patch("time.sleep", lambda s: real_sleep(0.2)):
            seconds, retries, result, err = _measure_latency.measure_call(flaky, "q")
        assert err is None
        assert retries == 1
        # timer must reset across the retry: excludes the 0.2s sleep
        assert seconds < 0.05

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


class TestPrintTable:
    def test_builds_table_string(self, capsys):
        results = [
            {"idx": 0, "baseline": {"seconds": 3.0, "answer": "a"},
             "agentic": {"seconds": 9.0, "answer": "b", "iterations": 1}},
            {"idx": 1, "baseline": {"seconds": None, "answer": "[PIPELINE ERROR] x"},
             "agentic": {"seconds": 5.0, "answer": "c", "iterations": 0}},
        ]
        _measure_latency._print_table(results)
        out = capsys.readouterr().out
        assert "3.0" in out
        assert "9.0" in out
        assert "ERROR" in out


class TestMainCli:
    def test_reset_removes_state(self, tmp_path, monkeypatch):
        st = tmp_path / "lat.state"
        st.write_text('{"done_idxs": [0]}', encoding="utf-8")
        monkeypatch.setattr(_measure_latency, "O_LATENCY_STATE", str(st))
        monkeypatch.setattr(_measure_latency, "O_LATENCY", str(tmp_path / "lat.json"))
        monkeypatch.setattr(_measure_latency, "setup_pipeline_components",
                            lambda: (object(), object(), object()))
        monkeypatch.setattr(_measure_latency, "_build_unthrottled_llm",
                            lambda: object())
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
        assert st.exists()
        assert json.loads(st.read_text(encoding="utf-8")) == {"done_idxs": [0]}

    def test_all_done_prints_complete_message(self, tmp_path, monkeypatch, capsys):
        st = tmp_path / "lat.state"
        st.write_text('{"done_idxs": [0]}', encoding="utf-8")
        monkeypatch.setattr(_measure_latency, "O_LATENCY_STATE", str(st))
        monkeypatch.setattr(_measure_latency, "O_LATENCY", str(tmp_path / "lat.json"))
        setup = MagicMock(return_value=(object(), object(), object()))
        build = MagicMock(return_value=lambda q: {"answer": "a", "contexts": [],
                                                  "iterations": 0,
                                                  "previous_queries": [],
                                                  "sub_questions": [],
                                                  "sub_answers": []})
        monkeypatch.setattr(_measure_latency, "setup_pipeline_components", setup)
        monkeypatch.setattr(_measure_latency, "build_agentic_rag", build)
        monkeypatch.setattr(_measure_latency, "load_eval_dataset",
                            lambda: [{"question": "Q", "ground_truth": "GT"}])
        with patch("sys.argv", ["_measure_latency.py"]):
            results, done = _measure_latency.main()
        out = capsys.readouterr().out
        assert "Semua idx sudah lengkap" in out
        assert results == []
        assert done == {0}
        setup.assert_not_called()
        build.assert_not_called()

    def test_all_done_with_prior_output_still_prints_message(self, tmp_path, monkeypatch, capsys):
        st = tmp_path / "lat.state"
        st.write_text('{"done_idxs": [0]}', encoding="utf-8")
        lat = tmp_path / "lat.json"
        lat.write_text(json.dumps({
            "config": {"timestamp": "2026-08-19T00:00:00", "retriever_k": 3,
                       "llm": "openai/gpt-oss-120b", "runs_per_idx": 1,
                       "dataset": "data/eval/eval_questions.jsonl (9 questions)"},
            "results": [{"idx": 0, "question": "Q", "ground_truth": "GT",
                         "baseline": {"seconds": 3.0, "answer": "a", "retries": 0,
                                      "contexts": [], "sources": [], "kw_missing": []},
                         "agentic": {"seconds": 9.0, "answer": "b", "retries": 0,
                                     "iterations": 1, "contexts": [], "sources": [],
                                     "previous_queries": [], "sub_questions": [],
                                     "sub_answers": [], "kw_missing": []}}],
            "summary": {"baseline_avg_seconds": 3.0, "agentic_avg_seconds": 9.0,
                        "ratio_agentic_vs_baseline": 3.0, "valid_count": 1,
                        "failed_count": 0},
        }), encoding="utf-8")
        monkeypatch.setattr(_measure_latency, "O_LATENCY_STATE", str(st))
        monkeypatch.setattr(_measure_latency, "O_LATENCY", str(lat))
        setup = MagicMock(return_value=(object(), object(), object()))
        build = MagicMock(return_value=lambda q: {"answer": "a", "contexts": [],
                                                  "iterations": 0,
                                                  "previous_queries": [],
                                                  "sub_questions": [],
                                                  "sub_answers": []})
        monkeypatch.setattr(_measure_latency, "setup_pipeline_components", setup)
        monkeypatch.setattr(_measure_latency, "build_agentic_rag", build)
        monkeypatch.setattr(_measure_latency, "load_eval_dataset",
                            lambda: [{"question": "Q", "ground_truth": "GT"}])
        with patch("sys.argv", ["_measure_latency.py"]):
            results, done = _measure_latency.main()
        out = capsys.readouterr().out
        assert "Semua idx sudah lengkap" in out
        assert results == []
        assert done == {0}
        setup.assert_not_called()
        build.assert_not_called()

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
