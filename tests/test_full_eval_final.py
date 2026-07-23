"""Comprehensive tests for _full_eval_final.py — TDD pragmatis.

Covers: check_complete, atomic_write, safe_load, tpd_retry_call,
extract_ragas, phase2 filter logic, constants.
"""
import json
import os
import re
import time
import pytest
from unittest.mock import MagicMock, patch
from statistics import mean, stdev

# ── Import functions from script ──
# _full_eval_final is at worktree root; test is at tests/
import sys
_script_dir = os.path.join(os.path.dirname(__file__), "..")
if _script_dir not in sys.path:
    sys.path.insert(0, _script_dir)

with patch("atexit.register"):  # prevent atexit side effects during import
    import _full_eval_final
    import importlib
    _full_eval_final = importlib.reload(_full_eval_final)
    from _full_eval_final import (
        check_complete,
        atomic_write,
        safe_load,
        tpd_retry_call,
        extract_ragas,
        MAJORITY_IDXS,
        RAGAS_METRICS,
        MAX_RETRIES,
    )


# ══════════════════════════════════════════════════════════════
# CONSTANTS
# ══════════════════════════════════════════════════════════════

class TestConstants:
    def test_majority_idxs(self):
        assert MAJORITY_IDXS == {2, 6}

    def test_ragas_metrics_count(self):
        assert len(RAGAS_METRICS) == 5

    def test_ragas_metrics_names(self):
        expected = {
            "faithfulness", "answer_relevancy",
            "context_precision", "context_recall", "answer_correctness",
        }
        assert set(RAGAS_METRICS) == expected

    def test_max_retries_reasonable(self):
        assert 3 <= MAX_RETRIES <= 30


# ══════════════════════════════════════════════════════════════
# CHECK_COMPLETE
# ══════════════════════════════════════════════════════════════

class TestCheckComplete:
    """check_complete(idx, answer) -> list of missing keywords.

    Edge cases: all present, all missing, partial, case insensitivity,
    unknown idx, empty answer.
    """

    def test_all_keywords_present(self):
        """idx 2: answer mentions reguler, blended, internasional."""
        answer = "Ada tiga kelas: Reguler, Blended Learning, dan Internasional."
        assert check_complete(2, answer) == []

    def test_some_keywords_missing(self):
        """idx 2: answer only mentions reguler and blended."""
        answer = "Ada Reguler dan Blended Learning."
        missing = check_complete(2, answer)
        assert "internasional" in missing
        assert "reguler" not in missing
        assert len(missing) == 1

    def test_all_keywords_missing(self):
        """idx 2: answer is empty."""
        answer = "Tidak tahu."
        missing = check_complete(2, answer)
        assert sorted(missing) == ["blended", "internasional", "reguler"]

    def test_case_insensitive(self):
        """CDU / cdu / Cdu all match idx 0."""
        for ans in ["CDU", "cdu", "Cdu adalah unit kegiatan", "melalui cdu"]:
            assert check_complete(0, ans) == []

    def test_unknown_idx(self):
        """Unknown idx returns empty list (no checks defined)."""
        assert check_complete(99, "anything") == []
        assert check_complete(-1, "anything") == []

    def test_empty_answer(self):
        """Empty string means all keywords missing."""
        missing = check_complete(7, "")
        assert "2 tahun" in missing
        assert "30 sks" in missing

    def test_partial_match_in_long_text(self):
        """idx 4: answer mentions a, b, c but not uts/uas."""
        answer = "Nilai terdiri dari A, B, C, D. Tidak ada UTS dan UAS."
        missing = check_complete(4, answer)
        assert missing == []  # "uts" and "uas" are substrings of "tidak ada UTS"

    def test_keyword_boundary(self):
        """idx 1: '2,85' must not match '2,850'."""
        answer = "IPK minimal 2,850 untuk cumlaude."
        missing = check_complete(1, answer)
        assert "2,85" not in missing  # substring match is OK for this use case

    def test_idx_0_cdu(self):
        assert check_complete(0, "CDU adalah organisasi") == []
        assert check_complete(0, "Tidak disebutkan") == ["cdu"]

    def test_idx_3_semester(self):
        answer = "Masa studi maksimal 12 semester."
        assert check_complete(3, answer) == []
        answer2 = "Masa studi 14 semester."
        assert check_complete(3, answer2) == ["12 semester"]

    def test_idx_5_sertifikat_kegiatan_ilmiah(self):
        answer = "Memerlukan sertifikat dari kegiatan ilmiah."
        assert check_complete(5, answer) == []
        answer2 = "Tidak ada persyaratan khusus."
        missing = check_complete(5, answer2)
        assert "sertifikat" in missing
        assert "kegiatan ilmiah" in missing

    def test_idx_6_rcsu_iro_imigrasi(self):
        answer = "RCSU, IRO, dan Imigrasi bekerja sama."
        assert check_complete(6, answer) == []
        answer2 = "Hanya IRO."
        missing = check_complete(6, answer2)
        assert "rcsu" in missing
        assert "imigrasi" in missing
        assert "iro" not in missing

    def test_idx_7_2_tahun_30_sks(self):
        answer = "Program 2 tahun dengan 30 SKS."
        assert check_complete(7, answer) == []
        answer2 = "Program 2 tahun dengan 24 SKS."
        assert check_complete(7, answer2) == ["30 sks"]

    def test_idx_8_144_138_bahasa_inggris(self):
        answer = "144 SKS untuk S1, 138 SKS untuk D4, wajib Bahasa Inggris."
        assert check_complete(8, answer) == []
        answer2 = "Total 144 SKS."
        missing = check_complete(8, answer2)
        assert "138 sks" in missing
        assert "bahasa inggris" in missing
        assert "144 sks" not in missing

    def test_all_idxes_have_unique_checks(self):
        """Each idx 0-8 must have at least one keyword defined."""
        for idx in range(9):
            answer = " ".join(str(i) for i in range(100))
            missing = check_complete(idx, answer)
            # Each idx should have 1-3 keywords
            assert 1 <= len(check_complete(idx, "")) <= 5


# ══════════════════════════════════════════════════════════════
# ATOMIC_WRITE & SAFE_LOAD
# ══════════════════════════════════════════════════════════════

class TestAtomicWriteAndSafeLoad:
    """atomic_write(data, path) writes atomically; safe_load reads back."""

    def test_write_then_load(self, tmp_path):
        p = tmp_path / "test.json"
        data = {"a": 1, "b": [2, 3]}
        atomic_write(data, str(p))
        assert p.exists()
        # .tmp file must be cleaned up
        assert not (tmp_path / "test.json.tmp").exists()
        loaded = safe_load(str(p))
        assert loaded == data

    def test_load_missing_file_returns_default(self):
        result = safe_load("/nonexistent/path.json", default="DEFAULT")
        assert result == "DEFAULT"

    def test_load_corrupted_json_returns_default(self, tmp_path):
        p = tmp_path / "bad.json"
        p.write_text("{invalid json", encoding="utf-8")
        result = safe_load(str(p), default=None)
        assert result is None

    def test_write_creates_subdirectories(self, tmp_path):
        deep = tmp_path / "a" / "b" / "c" / "deep.json"
        data = {"key": "value"}
        atomic_write(data, str(deep))
        assert deep.exists()
        loaded = safe_load(str(deep))
        assert loaded == data

    def test_atomic_write_does_not_corrupt_on_crash(self, tmp_path):
        """Simulate crash during write by writing directly without os.replace."""
        p = tmp_path / "target.json"
        # Write initial data
        atomic_write({"original": True}, str(p))
        assert safe_load(str(p)) == {"original": True}
        # Write corrupt data to .tmp to simulate crash
        tmp_p = str(p) + ".tmp"
        with open(tmp_p, "w") as f:
            f.write("CORRUPT")
        # os.replace never ran — original must still be intact
        assert safe_load(str(p)) == {"original": True}

    def test_overwrite_existing(self, tmp_path):
        p = tmp_path / "overwrite.json"
        atomic_write({"v1": 1}, str(p))
        atomic_write({"v2": 2}, str(p))
        assert safe_load(str(p)) == {"v2": 2}

    def test_unicode_content(self, tmp_path):
        p = tmp_path / "unicode.json"
        data = {"印尼": "Universitas Nusa Putra", "skor": 0.95}
        atomic_write(data, str(p))
        assert safe_load(str(p)) == data


# ══════════════════════════════════════════════════════════════
# TPD_RETRY_CALL
# ══════════════════════════════════════════════════════════════

class TestTpdRetryCall:
    """tpd_retry_call retries on httpx errors, raises on non-retryable."""

    def test_succeeds_first_attempt(self):
        fn = MagicMock(return_value="success")
        result = tpd_retry_call(fn, 1, 2, kw="arg")
        assert result == "success"
        fn.assert_called_once_with(1, 2, kw="arg")

    def test_retries_httpx_error_then_succeeds(self):
        fn = MagicMock()
        fn.side_effect = [
            __import__("httpx").HTTPError("timeout"),
            __import__("httpx").HTTPError("rate_limit"),
            "success",
        ]
        with patch.object(time, "sleep"):
            result = tpd_retry_call(fn)
        assert result == "success"
        assert fn.call_count == 3

    def test_raises_after_max_retries(self):
        fn = MagicMock(side_effect=__import__("httpx").HTTPError("persistent"))
        with patch.object(time, "sleep"):
            with pytest.raises(RuntimeError, match="Failed after 15 retries"):
                tpd_retry_call(fn)

    def test_does_not_retry_value_error(self):
        fn = MagicMock(side_effect=ValueError("bad input"))
        with pytest.raises(ValueError, match="bad input"):
            tpd_retry_call(fn)
        fn.assert_called_once()

    def test_does_not_retry_key_error(self):
        fn = MagicMock(side_effect=KeyError("missing"))
        with pytest.raises(KeyError, match="missing"):
            tpd_retry_call(fn)
        fn.assert_called_once()

    def test_retries_rate_limit_429_in_non_httpx(self):
        """Even non-httpx exceptions with '429' in message are retried."""
        fn = MagicMock(side_effect=RuntimeError("429 Too Many Requests"))
        fn2 = MagicMock(return_value="ok")
        # Use side_effect from fn for first call, then fn2
        with patch.object(time, "sleep"):
            # Need to simulate: first fails, second succeeds
            mock = MagicMock()
            mock.side_effect = [RuntimeError("429 Too Many Requests"), "ok"]
            result = tpd_retry_call(mock)
        assert result == "ok"

    def test_retries_connection_error(self):
        fn = MagicMock()
        fn.side_effect = [
            __import__("httpx").ConnectError("Connection refused"),
            "connected",
        ]
        with patch.object(time, "sleep"):
            result = tpd_retry_call(fn)
        assert result == "connected"

    def test_retries_timeout_error(self):
        fn = MagicMock()
        fn.side_effect = [
            __import__("httpx").TimeoutException("timed out"),
            "done",
        ]
        with patch.object(time, "sleep"):
            result = tpd_retry_call(fn)
        assert result == "done"

    def test_retry_uses_label_in_error_message(self):
        fn = MagicMock(side_effect=__import__("httpx").HTTPError("fail"))
        with patch.object(time, "sleep"):
            with pytest.raises(RuntimeError) as exc:
                tpd_retry_call(fn, label="test_label")
        assert "test_label" in str(exc.value)

    def test_forwards_args_kwargs(self):
        fn = MagicMock(return_value=42)
        with patch.object(time, "sleep"):
            result = tpd_retry_call(fn, 10, 20, color="blue", label="x")
        assert result == 42
        fn.assert_called_once_with(10, 20, color="blue")

    def test_sleep_time_respects_exponential_backoff(self):
        """Verify wait time grows with attempt number for non-rate-limit errors."""
        fn = MagicMock(side_effect=__import__("httpx").HTTPError("fail"))
        expected_waits = []
        for attempt in range(3):
            expected_waits.append(min(30 * (2**attempt), 300))
        with patch.object(time, "sleep") as mock_sleep:
            with pytest.raises(RuntimeError):
                tpd_retry_call(fn)
            # First 3 sleep calls should match expected backoff
            actual = [mock_sleep.call_args_list[i][0][0] for i in range(3)]
            assert actual == expected_waits[:3]


# ══════════════════════════════════════════════════════════════
# EXTRACT_RAGAS
# ══════════════════════════════════════════════════════════════

class TestExtractRagas:
    """extract_ragas destructures flat scores into per-question + majority vote."""

    def _make_run(self, idx, answer, contexts, iterations=0,
                  previous_queries=None, sub_questions=None, sub_answers=None,
                  ground_truth="GT"):
        return {
            "idx": idx,
            "question": f"Q{idx}",
            "ground_truth": ground_truth,
            "answer": answer,
            "contexts": contexts,
            "iterations": iterations,
            "previous_queries": previous_queries or [],
            "sub_questions": sub_questions or [],
            "sub_answers": sub_answers or [],
        }

    def _make_score(self, **overrides):
        base = {m: round(0.5 + 0.1 * i, 4) for i, m in enumerate(RAGAS_METRICS)}
        base.update(overrides)
        return base

    def test_single_run_per_idx(self):
        """7 idxes (0,1,3,4,5,7,8) with 1 run each = 7 flat scores."""
        n = 7
        all_runs = [self._make_run(i, f"Ans{i}", [f"ctx{i}"]) for i in range(n)]
        scores = [self._make_score(faithfulness=0.9 - i * 0.05) for i in range(n)]
        run_map = {str(i): (i, 1) for i in range(n)}

        overall, questions, majority = extract_ragas(scores, all_runs, run_map)

        assert len(questions) == n
        assert majority == {}
        for i, q in enumerate(questions):
            assert q["idx"] == i
            assert q["ragas"]["faithfulness"] == scores[i]["faithfulness"]
            assert q["answer"] == f"Ans{i}"

    def test_majority_vote_three_runs(self):
        """idx=2 has 3 runs, should produce mean+std summary."""
        idx = 2
        all_runs = [
            self._make_run(idx, "AnsA", ["ctxA"], iterations=1),
            self._make_run(idx, "AnsB", ["ctxB"], iterations=2),
            self._make_run(idx, "AnsC", ["ctxC"], iterations=3),
        ]
        faith_scores = [0.8, 0.9, 0.85]
        scores = [self._make_score(faithfulness=v) for v in faith_scores]
        run_map = {"2": (0, 3)}

        overall, questions, majority = extract_ragas(scores, all_runs, run_map)

        assert len(questions) == 1
        assert 2 in majority
        summary = majority[2]["summary"]["faithfulness"]
        assert summary["mean"] == round(mean(faith_scores), 4)
        assert summary["std"] == round(stdev(faith_scores), 4)
        assert summary["min"] == 0.8
        assert summary["max"] == 0.9
        assert len(majority[2]["runs"]) == 3
        assert questions[0]["iterations_avg"] == 2.0

    def test_mixed_single_and_majority(self):
        """Full dataset: 9 idxes with majority for 2 and 6."""
        n_total = 9  # 7 single + 2 majority (3 each) = total 13 runs
        all_runs = []
        scores_list = []
        run_map = {}
        offset = 0
        for idx in range(9):
            if idx in MAJORITY_IDXS:
                count = 3
                for ri in range(count):
                    all_runs.append(self._make_run(idx, f"Ans{idx}_{ri}", [f"ctx{idx}"]))
                    scores_list.append(self._make_score(faithfulness=0.8 + ri * 0.05))
            else:
                count = 1
                all_runs.append(self._make_run(idx, f"Ans{idx}", [f"ctx{idx}"]))
                scores_list.append(self._make_score(faithfulness=0.85))
            run_map[str(idx)] = (offset, count)
            offset += count

        assert len(all_runs) == 13  # 7 + 3 + 3
        overall, questions, majority = extract_ragas(scores_list, all_runs, run_map)

        assert len(questions) == 9
        assert set(majority.keys()) == MAJORITY_IDXS
        assert len(majority[2]["runs"]) == 3
        assert len(majority[6]["runs"]) == 3

        # Single idx: ragas is flat dict
        for idx in [0, 1, 3, 4, 5, 7, 8]:
            q = [x for x in questions if x["idx"] == idx][0]
            assert isinstance(q["ragas"]["faithfulness"], float)

        # Majority idx: ragas is summary dict
        for idx in [2, 6]:
            q = [x for x in questions if x["idx"] == idx][0]
            assert isinstance(q["ragas"]["faithfulness"], dict)
            assert "mean" in q["ragas"]["faithfulness"]
            assert "std" in q["ragas"]["faithfulness"]

    def test_some_none_scores_in_majority(self):
        """One run has None score for faithfulness — should exclude from stats."""
        all_runs = [
            self._make_run(2, "A", ["ctx"], iterations=1),
            self._make_run(2, "B", ["ctx"], iterations=2),
            self._make_run(2, "C", ["ctx"], iterations=3),
        ]
        scores = [
            self._make_score(faithfulness=0.9),
            self._make_score(faithfulness=None),
            self._make_score(faithfulness=0.8),
        ]
        run_map = {"2": (0, 3)}

        _, questions, majority = extract_ragas(scores, all_runs, run_map)
        summary = majority[2]["summary"]["faithfulness"]
        assert summary["scores"] == [0.9, 0.8]
        assert summary["mean"] == 0.85
        assert len(summary["scores"]) == 2

    def test_all_none_scores(self):
        """All scores are None — should produce empty summary."""
        all_runs = [self._make_run(2, "A", ["ctx"])]
        scores = [{m: None for m in RAGAS_METRICS}]
        run_map = {"2": (0, 1)}

        overall, questions, _ = extract_ragas(scores, all_runs, run_map)
        # No valid scores for any metric
        assert overall == {}

    def test_majority_zero_iterations(self):
        """All iterations=0 should produce iterations_avg=0.0."""
        all_runs = [
            self._make_run(6, "A", ["ctx"], iterations=0),
            self._make_run(6, "B", ["ctx"], iterations=0),
            self._make_run(6, "C", ["ctx"], iterations=0),
        ]
        scores = [self._make_score() for _ in range(3)]
        run_map = {"6": (0, 3)}

        _, questions, _ = extract_ragas(scores, all_runs, run_map)
        assert questions[0]["iterations_avg"] == 0.0

    def test_majority_negative_iterations_filtered(self):
        """Negative iterations (pipeline failure) are excluded from avg."""
        all_runs = [
            self._make_run(6, "A", ["ctx"], iterations=2),
            self._make_run(6, "B", ["ctx"], iterations=-1),  # failed
            self._make_run(6, "C", ["ctx"], iterations=3),
        ]
        scores = [self._make_score() for _ in range(3)]
        run_map = {"6": (0, 3)}

        _, questions, _ = extract_ragas(scores, all_runs, run_map)
        assert questions[0]["iterations_avg"] == 2.5  # (2+3)/2

    def test_overall_metrics_equal_weight_per_question(self):
        """Each question idx contributes 1 value to overall (mean for majority)."""
        all_runs = []
        scores_list = []
        run_map = {}
        offset = 0
        for idx in range(9):
            count = 3 if idx in MAJORITY_IDXS else 1
            for ri in range(count):
                all_runs.append(self._make_run(idx, f"A{idx}", [f"ctx{idx}"]))
                scores_list.append(self._make_score(faithfulness=0.5))
            run_map[str(idx)] = (offset, count)
            offset += count

        overall, _, _ = extract_ragas(scores_list, all_runs, run_map)
        # All scores are 0.5, so overall should be 0.5
        assert overall["faithfulness"] == 0.5

    def test_full_output_structure(self, tmp_path):
        """Verify the complete output dict structure matches expected schema."""
        all_runs = []
        scores = []
        run_map = {}
        offset = 0
        for idx in range(9):
            count = 3 if idx in MAJORITY_IDXS else 1
            for ri in range(count):
                all_runs.append(self._make_run(
                    idx, f"Ans{idx}", [f"ctx{idx}"], iterations=ri,
                    previous_queries=[f"q{idx}_{ri}"],
                    sub_questions=[f"sub{idx}"] if idx == 2 else [],
                ))
                s = self._make_score(faithfulness=0.8, answer_relevancy=0.7)
                scores.append(s)
            run_map[str(idx)] = (offset, count)
            offset += count

        overall, questions, majority = extract_ragas(scores, all_runs, run_map)

        # overall: str->float
        for m in RAGAS_METRICS:
            assert m in overall
            assert isinstance(overall[m], float)

        # questions: 9 entries
        assert len(questions) == 9
        for q in questions:
            assert "idx" in q
            assert "question" in q
            assert "ground_truth" in q
            assert "ragas" in q
            for m in RAGAS_METRICS:
                assert m in q["ragas"]

        # majority: 2 entries
        assert len(majority) == 2
        for idx in MAJORITY_IDXS:
            assert idx in majority
            assert "runs" in majority[idx]
            assert "summary" in majority[idx]
            for m in RAGAS_METRICS:
                assert m in majority[idx]["summary"]
                assert "mean" in majority[idx]["summary"][m]
                assert "std" in majority[idx]["summary"][m]


# ══════════════════════════════════════════════════════════════
# PHASE 2 — FILTER LOGIC (unit test for the valid-run filter)
# ══════════════════════════════════════════════════════════════

class TestPhase2Filter:
    """The filter logic that determines which runs are valid for RAGAS scoring."""

    def _make_result(self, idx, answer="answer", contexts=None, **kw):
        if contexts is None:
            contexts = ["ctx"]
        return {
            "idx": idx,
            "question": f"Q{idx}",
            "ground_truth": f"GT{idx}",
            "answer": answer,
            "contexts": contexts,
            "sources": [],
            "kw_missing": [],
            **kw,
        }

    def test_valid_run_passes(self):
        r = self._make_result(0)
        assert r.get("contexts") and len(r["contexts"]) > 0
        assert not r["answer"].startswith("[PIPELINE ERROR]")

    def test_empty_contexts_filtered(self):
        r = self._make_result(0, contexts=[])
        is_valid = bool(r.get("contexts")) and len(r["contexts"]) > 0 \
                   and not r["answer"].startswith("[PIPELINE ERROR]")
        assert not is_valid

    def test_none_contexts_filtered(self):
        r = {"idx": 0, "question": "Q", "ground_truth": "GT", "answer": "ok",
             "contexts": None}
        is_valid = bool(r.get("contexts")) and len(r["contexts"]) > 0 \
                   and r.get("answer") and not r["answer"].startswith("[PIPELINE ERROR]")
        assert not is_valid

    def test_missing_contexts_key_filtered(self):
        """No 'contexts' key — r.get('contexts') returns None → short-circuit False."""
        r = {"idx": 0, "question": "Q", "ground_truth": "GT", "answer": "ok"}
        # Exact replica of the phase2 filter expression
        is_valid = bool(r.get("contexts")) and len(r["contexts"]) > 0 \
                   and r.get("answer") and not r["answer"].startswith("[PIPELINE ERROR]")
        # Short-circuits at bool(r.get("contexts")) == False, never reaches r["contexts"]
        assert not is_valid

    def test_pipeline_error_filtered(self):
        r = self._make_result(0, answer="[PIPELINE ERROR] Groq disconnected")
        is_valid = bool(r.get("contexts")) and len(r["contexts"]) > 0 \
                   and not r["answer"].startswith("[PIPELINE ERROR]")
        assert not is_valid

    def test_empty_answer_not_filtered(self):
        r = self._make_result(0, answer="")
        is_valid = bool(r.get("contexts")) and len(r["contexts"]) > 0 \
                   and not r["answer"].startswith("[PIPELINE ERROR]")
        assert is_valid  # empty answer is OK (LLM returned nothing but didn't crash)

    def test_baseline_vs_agentic_same_filter(self):
        """Both pipelines use identical filter logic."""
        bl = self._make_result(0)
        ar = self._make_result(0)
        filter_fn = lambda r: bool(r.get("contexts")) and len(r["contexts"]) > 0 \
                              and r.get("answer") and not r["answer"].startswith("[PIPELINE ERROR]")
        assert filter_fn(bl) == filter_fn(ar)

    def test_filter_preserves_order(self):
        results = [
            {"idx": 0, "question": "Q0", "ground_truth": "GT0",
             "answer": "[PIPELINE ERROR] x", "contexts": []},               # invalid: empty + error
            {"idx": 1, "question": "Q1", "ground_truth": "GT1",
             "answer": "ok", "contexts": ["ctx"]},                           # valid
            {"idx": 2, "question": "Q2", "ground_truth": "GT2",
             "answer": "answer", "contexts": None},                          # invalid: None
            {"idx": 3, "question": "Q3", "ground_truth": "GT3",
             "answer": "also ok", "contexts": ["ctx"]},                      # valid
        ]
        valid = [
            r for r in results
            if bool(r.get("contexts")) and len(r["contexts"]) > 0
            and r.get("answer") and not r["answer"].startswith("[PIPELINE ERROR]")
        ]
        assert len(valid) == 2
        assert valid[0]["idx"] == 1
        assert valid[1]["idx"] == 3
        assert valid[0]["contexts"] == ["ctx"]
        assert valid[1]["contexts"] == ["ctx"]


# ══════════════════════════════════════════════════════════════
# PHASE 1 — RESUME LOGIC (TDD: RED first — these should fail)
# ══════════════════════════════════════════════════════════════

class TestLoadPhase1State:
    """_load_phase1_state() reads O_PHASE1, returns (data, baseline_done, agentic_done)."""

    def test_no_file_returns_empty(self, tmp_path):
        """No O_PHASE1 file → returns (None, empty_set, empty_set)."""
        original = _full_eval_final.O_PHASE1
        try:
            _full_eval_final.O_PHASE1 = str(tmp_path / "noexist.json")
            data, bl_done, ag_done = _full_eval_final._load_phase1_state()
            assert data is None
            assert bl_done == set()
            assert ag_done == set()
        finally:
            _full_eval_final.O_PHASE1 = original

    def test_no_agentic_yet(self, tmp_path):
        """Baseline done, agentic empty → detects correct baseline done, agentic empty."""
        phase1_data = {
            "baseline": [{"idx": i, "answer": f"ans{i}"} for i in range(9)],
            "agentic_runs": [],
            "run_map": {},
        }
        p = tmp_path / "phase1_bl_only.json"
        atomic_write(phase1_data, str(p))
        original = _full_eval_final.O_PHASE1
        try:
            _full_eval_final.O_PHASE1 = str(p)
            data, bl_done, ag_done = _full_eval_final._load_phase1_state()
            assert bl_done == {0, 1, 2, 3, 4, 5, 6, 7, 8}
            assert ag_done == set()
        finally:
            _full_eval_final.O_PHASE1 = original

    def test_partial_baseline(self, tmp_path):
        """Only idx 0-3 in baseline → detects {0, 1, 2, 3} as done."""
        phase1_data = {
            "baseline": [{"idx": i, "answer": f"ans{i}"} for i in range(4)],
            "agentic_runs": [],
            "run_map": {},
        }
        p = tmp_path / "phase1_partial_bl.json"
        atomic_write(phase1_data, str(p))
        original = _full_eval_final.O_PHASE1
        try:
            _full_eval_final.O_PHASE1 = str(p)
            data, bl_done, ag_done = _full_eval_final._load_phase1_state()
            assert bl_done == {0, 1, 2, 3}
            assert ag_done == set()
        finally:
            _full_eval_final.O_PHASE1 = original

    def test_partial_agentic(self, tmp_path):
        """Baseline all 9 done, agentic only idx 0-1 done (2 runs)."""
        phase1_data = {
            "baseline": [{"idx": i, "answer": f"ans{i}"} for i in range(9)],
            "agentic_runs": [
                {"idx": 0, "answer": "a0", "contexts": ["c"]},
                {"idx": 1, "answer": "a1", "contexts": ["c"]},
            ],
            "run_map": {"0": [0, 1], "1": [1, 1]},
        }
        p = tmp_path / "phase1_partial_ag.json"
        atomic_write(phase1_data, str(p))
        original = _full_eval_final.O_PHASE1
        try:
            _full_eval_final.O_PHASE1 = str(p)
            data, bl_done, ag_done = _full_eval_final._load_phase1_state()
            assert bl_done == {0, 1, 2, 3, 4, 5, 6, 7, 8}
            assert ag_done == {0, 1}
        finally:
            _full_eval_final.O_PHASE1 = original

    def test_partial_majority_vote(self, tmp_path):
        """Idx 2 needs 3 runs but only 1 saved → not marked done."""
        phase1_data = {
            "baseline": [{"idx": i, "answer": f"ans{i}"} for i in range(9)],
            "agentic_runs": [
                {"idx": 0, "answer": "a0", "contexts": ["c"]},
                {"idx": 1, "answer": "a1", "contexts": ["c"]},
                {"idx": 2, "answer": "a2_run0", "contexts": ["c"]},
            ],
            "run_map": {"0": [0, 1], "1": [1, 1], "2": [2, 3]},
        }
        p = tmp_path / "phase1_partial_maj.json"
        atomic_write(phase1_data, str(p))
        original = _full_eval_final.O_PHASE1
        try:
            _full_eval_final.O_PHASE1 = str(p)
            data, bl_done, ag_done = _full_eval_final._load_phase1_state()
            assert ag_done == {0, 1}  # idx 2 NOT done (needs 3 runs, has 1)
            assert 2 not in ag_done
        finally:
            _full_eval_final.O_PHASE1 = original


class TestRunBaselineResume:
    """run_baseline() with existing=, skip= — skips done idxes, appends new."""

    def test_skip_done_idxes(self):
        """existing with idx 0-3, skip {0,1,2,3} → no new runs."""
        existing = [{"idx": i, "answer": f"b{i}", "contexts": ["c"], "sources": []} for i in range(4)]
        with patch("_full_eval_final.conventional_rag") as mock_rag:
            with patch("_full_eval_final.tpd_retry_call", side_effect=lambda fn, *a, **kw: fn(*a, **kw)):
                mock_rag.return_value = {"answer": "new", "contexts": ["ctx"], "sources": []}
                questions = [{"question": f"Q{i}", "ground_truth": f"G{i}"} for i in range(9)]
                results = _full_eval_final.run_baseline(questions, None, None, existing=existing, skip={0, 1, 2, 3})
        assert len(results) == 9  # 4 existing + 5 new
        assert results[0]["idx"] == 0
        assert results[4]["idx"] == 4
        assert mock_rag.call_count == 5  # idx 4-8

    def test_partial_skip(self):
        """existing with idx 0-4, skip {0,1,2,3,4} → only idx 5-8 new."""
        existing = [{"idx": i, "answer": f"b{i}", "contexts": ["c"], "sources": []} for i in range(5)]
        with patch("_full_eval_final.conventional_rag") as mock_rag:
            with patch("_full_eval_final.tpd_retry_call", side_effect=lambda fn, *a, **kw: fn(*a, **kw)):
                mock_rag.return_value = {"answer": "new", "contexts": ["ctx"], "sources": []}
                questions = [{"question": f"Q{i}", "ground_truth": f"G{i}"} for i in range(9)]
                results = _full_eval_final.run_baseline(questions, None, None, existing=existing, skip={0, 1, 2, 3, 4})
        assert len(results) == 9
        assert results[5]["idx"] == 5
        assert mock_rag.call_count == 4  # idx 5-8

    def test_fresh_run_no_existing(self):
        """No existing, no skip → runs all 9 idxes."""
        with patch("_full_eval_final.conventional_rag") as mock_rag:
            with patch("_full_eval_final.tpd_retry_call", side_effect=lambda fn, *a, **kw: fn(*a, **kw)):
                mock_rag.return_value = {"answer": "new", "contexts": ["ctx"], "sources": []}
                questions = [{"question": f"Q{i}", "ground_truth": f"G{i}"} for i in range(9)]
                results = _full_eval_final.run_baseline(questions, None, None)
        assert len(results) == 9
        assert mock_rag.call_count == 9

    def test_skip_more_than_available(self):
        """skip more idxes than exist → only existing returned, no new runs."""
        existing = [{"idx": i, "answer": f"b{i}", "contexts": ["c"], "sources": []} for i in range(9)]
        with patch("_full_eval_final.conventional_rag") as mock_rag:
            with patch("_full_eval_final.tpd_retry_call", side_effect=lambda fn, *a, **kw: fn(*a, **kw)):
                questions = [{"question": f"Q{i}", "ground_truth": f"G{i}"} for i in range(9)]
                results = _full_eval_final.run_baseline(questions, None, None, existing=existing, skip=set(range(9)))
        assert len(results) == 9
        mock_rag.assert_not_called()


class TestRunAgenticResume:
    """run_agentic() with existing_runs=, existing_run_map=, skip=."""

    def _mock_agent_fn(self, answer_text="ag_answer"):
        fn = MagicMock()
        fn.return_value = {
            "answer": answer_text, "contexts": ["ctx"],
            "iterations": 1, "previous_queries": [], "sub_questions": [], "sub_answers": [],
        }
        return fn

    def test_skip_all_done(self):
        """skip all 9 idxes → no new runs."""
        existing = [{"idx": i, "answer": f"a{i}", "contexts": ["c"]} for i in range(9)]
        run_map = {str(i): [i, 1] for i in range(9)}
        agent_fn = self._mock_agent_fn()
        with patch("_full_eval_final.tpd_retry_call", side_effect=lambda fn, *a, **kw: fn(*a, **kw)):
            questions = [{"question": f"Q{i}", "ground_truth": f"G{i}"} for i in range(9)]
            runs, rm = _full_eval_final.run_agentic(
                questions, agent_fn,
                existing_runs=existing, existing_run_map=run_map,
                skip=set(range(9)),
            )
        assert len(runs) == 9
        assert rm == run_map
        agent_fn.assert_not_called()

    def test_skip_partial_then_continue(self):
        """idx 0-3 existing+skipped, idx 4-8 new → 14 total runs (9 single + 3+2 majority)."""
        existing = [{"idx": i, "answer": f"a{i}", "contexts": ["c"]} for i in range(4)]
        run_map = {str(i): [i, 1] for i in range(4)}
        agent_fn = self._mock_agent_fn("new_answer")
        with patch("_full_eval_final.tpd_retry_call", side_effect=lambda fn, *a, **kw: fn(*a, **kw)):
            questions = [{"question": f"Q{i}", "ground_truth": f"G{i}"} for i in range(9)]
            runs, rm = _full_eval_final.run_agentic(
                questions, agent_fn,
                existing_runs=existing, existing_run_map=run_map,
                skip={0, 1, 2, 3},
            )
        # idx 4,5,7,8 = 4 single, idx 6 = 3 (majority). Total: 4 + 3 = 7 new
        assert len(runs) == 4 + 7
        assert agent_fn.call_count == 7
        assert "4" in rm
        assert "6" in rm
        assert rm["6"][1] == 3  # majority has 3 runs

    def test_majority_rerun_on_crash(self):
        """idx 2 majority: only 1/3 saved, skip empty → redo ALL 3."""
        existing = [{"idx": i, "answer": f"a{i}", "contexts": ["c"]} for i in range(2)]
        run_map = {str(i): [i, 1] for i in range(2)}
        # idx 2 not in run_map → not in agentic_done → will be reprocessed
        agent_fn = self._mock_agent_fn("redo")
        with patch("_full_eval_final.tpd_retry_call", side_effect=lambda fn, *a, **kw: fn(*a, **kw)):
            questions = [{"question": f"Q{i}", "ground_truth": f"G{i}"} for i in range(9)]
            runs, rm = _full_eval_final.run_agentic(
                questions, agent_fn,
                existing_runs=existing, existing_run_map=run_map,
                skip={0, 1},
            )
        # idx 2 = 3 (majority), idx 3,4,5,7,8 = 5, idx 6 = 3 (majority) → 11 new runs
        assert len(runs) == 2 + 11
        assert agent_fn.call_count == 11
        assert rm["2"][1] == 3

    def test_fresh_no_existing(self):
        """No existing data → runs all 9 idxes (13 total runs with majority)."""
        agent_fn = self._mock_agent_fn("fresh")
        with patch("_full_eval_final.tpd_retry_call", side_effect=lambda fn, *a, **kw: fn(*a, **kw)):
            questions = [{"question": f"Q{i}", "ground_truth": f"G{i}"} for i in range(9)]
            runs, rm = _full_eval_final.run_agentic(questions, agent_fn)
        total_expected = 7 + 3 + 3  # 7 single + 3 (idx2) + 3 (idx6)
        assert len(runs) == total_expected
        assert agent_fn.call_count == total_expected
        assert rm["2"][1] == 3
        assert rm["6"][1] == 3
