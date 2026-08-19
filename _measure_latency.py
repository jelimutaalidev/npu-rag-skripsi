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
    for kw in ("429", "rate_limit", "rate limit", "timeout", "timed",
               "connection", "nameresolution", "ssleof"):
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
