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

from langchain_groq import ChatGroq
from _full_eval_final import atomic_write, safe_load, check_complete, MAX_RETRIES
from src.evaluate import load_eval_dataset, setup_pipeline_components
from src.conventional_rag import conventional_rag
from src.agentic_rag import build_agentic_rag

O_LATENCY = "data/results/latency_results.json"
O_LATENCY_STATE = "data/results/latency_results.state"

LLM_MODEL = "openai/gpt-oss-120b"


def _build_unthrottled_llm(model=LLM_MODEL):
    """Unthrottled ChatGroq for pure-execution latency runs.

    setup_pipeline_components() wraps the LLM in an InMemoryRateLimiter
    (30 req/min). That shared bucket would block llm.invoke INSIDE the timed
    window once drained, inflating agentic seconds and bleeding into the next
    idx's baseline. The retry/backoff in measure_call is the rate-limit safety
    net, and its sleep is excluded from timing, so no throttling is needed here.
    """
    return ChatGroq(model=model, temperature=0)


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


def _write_output(results, done, o_latency, o_state):
    payload = {
        "config": {
            "timestamp": datetime.now().isoformat(),
            "retriever_k": 3,
            "llm": "openai/gpt-oss-120b",
            "rate_limited": False,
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
    prior = safe_load(o_latency, default={}).get("results", [])
    records = {r["idx"]: r for r in prior}

    total = len([i for i in range(len(questions))
                 if idx_filter is None or i in idx_filter])
    measured = 0

    def _q_snippet(q, width=55):
        text = q.get("question", "")
        return text[:width] + ("…" if len(text) > width else "")

    for idx, q in enumerate(questions):
        if idx_filter is not None and idx not in idx_filter:
            continue
        if idx in done:
            console.print(f"  [{idx}] SKIP (resume)")
            continue

        measured += 1
        cat = q.get("category", "?")
        console.print(f"\n[bold cyan][{measured}/{total}] idx {idx} ({cat})[/] {_q_snippet(q)}")

        console.print(f"    [dim]baseline: retrieval + 1 LLM call...[/]")
        b_sec, b_ret, b_out, b_err = measure_call(
            baseline_fn, q["question"], retriever, llm, label=f"baseline_{idx}")
        if b_err is not None:
            b_out = {"answer": f"[PIPELINE ERROR] {b_err}", "contexts": [], "sources": []}
            console.print(f"    baseline [red]ERROR[/] — {b_err[:90]}")
        else:
            console.print(f"    baseline [green]OK[/] {b_sec:.2f}s ({b_ret} retries)")
        baseline = build_baseline_record(idx, q, b_out, b_sec, b_ret)

        console.print(f"    [dim]agentic: decompose → query → retrieve → grade → synthesize...[/]")
        a_sec, a_ret, a_out, a_err = measure_call(
            agent_fn, q["question"], label=f"agentic_{idx}")
        if a_err is not None:
            a_out = {"answer": f"[PIPELINE ERROR] {a_err}", "contexts": [],
                     "sources": [], "iterations": -1}
            console.print(f"    agentic [red]ERROR[/] — {a_err[:90]}")
        else:
            console.print(f"    agentic [green]OK[/] {a_sec:.2f}s ({a_out.get('iterations', 0)} iters, {a_ret} retries)")
        agentic = build_agentic_record(idx, q, a_out, a_sec, a_ret)

        records[idx] = {"idx": idx, "question": q.get("question", ""),
                        "baseline": baseline, "agentic": agentic}
        if b_sec is not None and a_sec is not None:
            done.add(idx)

        results = [records[i] for i in sorted(records)]
        _write_output(results, done, o_latency, o_state)
        console.print(f"    [dim]checkpoint saved ({len(done)}/{len(questions)} done)[/]")

    results = [records[i] for i in sorted(records)]
    return results, done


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

    questions = load_eval_dataset()
    idx_filter = set(args.idx) if args.idx is not None else None
    if idx_filter is not None:
        valid = set(range(len(questions)))
        out_of_range = idx_filter - valid
        if out_of_range:
            console.print(f"[yellow]WARNING: ignoring out-of-range idx: {sorted(out_of_range)}[/]")
        idx_filter = idx_filter & valid

    done_init = set() if args.reset else None
    done = done_init if done_init is not None else load_state(O_LATENCY_STATE)
    pending = [i for i in range(len(questions))
               if (idx_filter is None or i in idx_filter) and i not in done]
    if not pending:
        console.print("[bold]Semua idx sudah lengkap — tidak ada yang perlu diukur.[/]")
        return [], done

    console.print("[bold cyan]Setting up components...[/]")
    _, retriever, _ = setup_pipeline_components()
    llm = _build_unthrottled_llm()
    agent_fn = build_agentic_rag(retriever, llm)
    console.print(f"[dim]Measuring {len(pending)} idx: baseline (1x LLM) vs agentic (multi-step graph), {len(questions)} total[/]")

    results, done = measure_all(
        questions, llm, retriever, agent_fn,
        idx_filter=idx_filter, done_idxs=done_init,
        o_latency=O_LATENCY, o_state=O_LATENCY_STATE,
    )
    if not results:
        console.print("[bold]Semua idx sudah lengkap — tidak ada yang perlu diukur.[/]")
        return results, done
    _print_table(results)
    console.print(f"[bold green]Selesai.[/] Hasil tersimpan di {O_LATENCY} ({len(done)}/{len(questions)} idx terukur)")
    return results, done


if __name__ == "__main__":
    main()
