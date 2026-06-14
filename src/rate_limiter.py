"""Rate limiting utilities for Groq API calls.

Handles two types of limits:
1. RPM (Requests Per Minute): Max 30 requests/minute
2. TPM (Tokens Per Minute): Max 8000 tokens/minute

All Groq LLM calls should go through this module to respect rate limits.
"""
import time
import threading
import os
import asyncio
from functools import wraps
from langchain_core.rate_limiters import InMemoryRateLimiter


RPM_LIMIT = 30
TPM_LIMIT = 8000
TPM_SAFE = 6000

_rpm_limiter = None
_tpm_bucket = None
_tpm_lock = threading.Lock()
_last_reset_time = None
_bucket_tokens = 0


def get_rpm_limiter():
    """Get singleton RPM rate limiter (30 requests/min)."""
    global _rpm_limiter
    if _rpm_limiter is None:
        _rpm_limiter = InMemoryRateLimiter(
            requests_per_second=RPM_LIMIT / 60,
            check_every_n_seconds=0.1,
            max_bucket_size=RPM_LIMIT,
        )
    return _rpm_limiter


async def async_wait_for_rate_limit():
    """Async wait for RPM rate limit."""
    loop = asyncio.get_event_loop()
    await loop.run_in_executor(None, lambda: get_rpm_limiter().acquire())


def _estimate_tokens(text: str) -> int:
    """Estimate token count from text."""
    return max(1, len(text) // 4)


def _wait_for_tpm(tokens: int):
    """Wait until TPM budget allows the requested tokens."""
    global _last_reset_time, _bucket_tokens, _tpm_lock

    with _tpm_lock:
        now = time.time()

        if _last_reset_time is None:
            _last_reset_time = now
            _bucket_tokens = 0

        elapsed = now - _last_reset_time
        if elapsed >= 60:
            _last_reset_time = now
            _bucket_tokens = 0
        elif _bucket_tokens >= TPM_SAFE:
            sleep_time = 60 - elapsed + 2
            time.sleep(sleep_time)
            _last_reset_time = time.time()
            _bucket_tokens = 0

        _bucket_tokens += tokens


async def async_wait_for_tpm(text: str):
    """Async wait for TPM budget, estimating tokens from text."""
    tokens = _estimate_tokens(text)
    loop = asyncio.get_event_loop()
    await loop.run_in_executor(None, lambda: _wait_for_tpm(tokens))


def rate_limited_sync(llm, requests_per_min: int = RPM_LIMIT):
    """Create a rate-limited version of a sync LLM."""
    limiter = InMemoryRateLimiter(
        requests_per_second=requests_per_min / 60,
        check_every_n_seconds=0.1,
        max_bucket_size=requests_per_min,
    )
    return llm.with_config(configurable={"rate_limiter": limiter})


def wait_for_rate_limit():
    """Synchronous wait for RPM rate limit."""
    get_rpm_limiter().acquire()