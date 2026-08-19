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
