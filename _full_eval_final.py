"""Final evaluation: full 9-query re-run on rebuilt ChromaDB (269 chunks).

Config: H1+H2, chunk_size=2000, overlap=200, retriever k=3.
Majority vote (3x) for idx 2, 6. Single run for all others.
RAGAS scoring is separate Phase 2 — run only if Phase 1 succeeds.
Clobber-free: results_FINAL.json only written once Phase 2 completes.

Usage:
  python _full_eval_final.py             # Phase 1 + Phase 2
  python _full_eval_final.py --phase 1   # Only pipeline execution
  python _full_eval_final.py --phase 2   # Only RAGAS scoring (resume)

Outputs:
  data/results/results_FINAL_phase1.json  — Phase 1 raw data
  data/results/results_FINAL.json         — Full with RAGAS scores
"""
import sys
import os
import json
import time
import re
import atexit
import argparse
import traceback
import httpx
from datetime import datetime
from statistics import mean, stdev
from collections import defaultdict

from rich.console import Console
from rich.table import Table
from rich.text import Text
from rich.panel import Panel
from rich import box

console = Console()

os.environ["LANGSMITH_TRACING"] = "false"
os.environ["LANGCHAIN_TRACING_V2"] = "false"

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _SCRIPT_DIR)
os.chdir(_SCRIPT_DIR)

sys.stdout.reconfigure(encoding="utf-8")

from dotenv import load_dotenv
load_dotenv(os.path.join(_SCRIPT_DIR, ".env"))

from src.evaluate import (
    load_eval_dataset,
    setup_pipeline_components,
    compute_ragas_metrics,
    print_comparison,
)
from src.conventional_rag import conventional_rag
from src.agentic_rag import build_agentic_rag

MAJORITY_IDXS = {2, 6}
O_PHASE1 = "data/results/results_FINAL_phase1.json"
O_FINAL = "data/results/results_FINAL.json"
O_PHASE2_STATE = "data/results/phase2_state.json"
RAGAS_METRICS = [
    "faithfulness",
    "answer_relevancy",
    "context_precision",
    "context_recall",
    "answer_correctness",
]
MAX_RETRIES = 15

# ── Resume state tracking ──
# Saved to O_PHASE1 after each baseline/agentic idx completes.
# On restart, _load_phase1_state() reads O_PHASE1 and determines
# which idxes are done, so run_baseline/run_agentic can skip them.


# ══════════════════════════════════════════════
# UI HELPERS
# ══════════════════════════════════════════════

def _status_tag(ok: bool) -> Text:
    return Text('PASS', style='bold green') if ok else Text('FAIL', style='bold red')


def _welcome_banner(baseline_done: set, agentic_done: set):
    has_resume = bool(baseline_done) or bool(agentic_done)
    if has_resume:
        body = (
            '[bold]Resume[/]\n'
            f'  Baseline done: {len(baseline_done)}/9\n'
            f'  Agentic  done: {len(agentic_done)}/9\n'
            f'  [{", ".join(str(i) for i in sorted(baseline_done))}]\n'
        )
    else:
        body = (
            '[bold]Start fresh[/]\n'
            '  Baseline: 9 idxes (1 run each)\n'
            '  Agentic : 13 total runs (idx 2,6 = 3×, others 1×)\n'
        )
    body += (
        '\n[bold]Config[/]\n'
        f'  retriever k  = 3\n'
        f'  model        = openai/gpt-oss-120b\n'
        f'  TPD retry    = max {MAX_RETRIES}x\n'
        f'  Majority     = idx 2, 6 ({3}x run)\n'
        f'  RAGAS Phase 2 = terpisah (--phase 2)\n'
    )
    console.print(Panel(
        Text.from_markup(body),
        title='[bold]FINAL EVALUATION[/]',
        border_style='blue',
        padding=(1, 2),
    ))


def _results_table(baseline, agentic_runs, run_map):
    table = Table(
        title='Phase 1 — Keyword Check Results',
        box=box.SIMPLE_HEAVY,
        title_style='bold',
    )
    table.add_column('IDX', style='cyan')
    table.add_column('Baseline', justify='center')
    table.add_column('Agentic', justify='center')
    table.add_column('Iters', justify='center')
    table.add_column('Diff', justify='center', style='bold')

    for r in baseline:
        idx = r["idx"]
        b_ok = not r.get("kw_missing", [])
        start, count = run_map.get(str(idx), (0, 0))
        a_segment = agentic_runs[start:start + count]
        a_oks = sum(1 for ar in a_segment if not ar.get("kw_missing", []))
        a_total = len(a_segment)
        a_iters = ",".join(str(ar.get("iterations", "?")) for ar in a_segment)
        if not b_ok and a_oks > 0:
            diff = 'Agentic > Baseline'
        elif not b_ok and a_oks == 0:
            diff = 'Both fail'
        elif b_ok and a_oks > 0:
            diff = 'Both succeed'
        else:
            diff = 'Baseline > Agentic'
        table.add_row(
            str(idx),
            _status_tag(b_ok).plain,
            f'{_status_tag(a_oks > 0).plain} ({a_oks}/{a_total})',
            a_iters,
            diff,
        )
    return table


# ══════════════════════════════════════════════
# HELPERS
# ══════════════════════════════════════════════

def atomic_write(data, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(tmp, path)


def safe_load(path, default=None):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError, ValueError):
        return default


def _retry_style(attempt: int):
    """Color gradient: green→yellow→red as retries increase."""
    if attempt < 3:
        return 'yellow'
    if attempt < 8:
        return 'bright_yellow'
    return 'red'


def tpd_retry_call(fn, *args, label="", **kwargs):
    """Call fn with retry — parses Groq rate-limit wait from error message."""
    last_err = None
    for attempt in range(MAX_RETRIES):
        try:
            return fn(*args, **kwargs)
        except (httpx.HTTPError, httpx.TimeoutException, httpx.ConnectError) as he:
            last_err = str(he)
        except Exception as e:
            last_err = str(e)
            if "429" not in last_err and "rate_limit" not in last_err.lower() \
               and "Timeout" not in last_err and "Connection" not in last_err \
               and "NameResolution" not in last_err and "SSLEOF" not in last_err:
                raise
        m = re.search(r"in (\d+)m([\d.]+)s", last_err)
        if m:
            wait = int(m.group(1)) * 60 + float(m.group(2)) + 5
        else:
            wait = min(30 * (2**attempt), 300)
        # Detect error type for richer message
        err_lower = last_err.lower()
        if '429' in last_err or 'rate_limit' in err_lower:
            icon, etype = '⏳', 'RATE LIMIT'
        elif 'timeout' in err_lower or 'timed out' in err_lower:
            icon, etype = '⌛', 'TIMEOUT'
        elif 'connection' in err_lower or 'econnrefused' in err_lower:
            icon, etype = '🔌', 'CONNECTION'
        elif 'resolv' in err_lower or 'dns' in err_lower:
            icon, etype = '🌐', 'DNS'
        else:
            icon, etype = '⚠️', 'NETWORK'
        style = _retry_style(attempt)
        console.print(f"    {icon} [{style}]{etype}[/] [{label}] "
                      f"[dim]retry {attempt+1}/{MAX_RETRIES} after {wait:.0f}s[/]")
        time.sleep(wait)
    raise RuntimeError(f"[{label}] Failed after {MAX_RETRIES} retries: {last_err}")


def check_complete(idx: int, answer: str):
    """Quick keyword check — mirrors _exec_tugas3.py logic."""
    checks = {
        0: ["cdu"],
        1: ["2,85"],
        2: ["reguler", "blended", "internasional"],
        3: ["12 semester"],
        4: ["a", "b", "c", "uts", "uas"],
        5: ["sertifikat", "kegiatan ilmiah"],
        6: ["rcsu", "iro", "imigrasi"],
        7: ["2 tahun", "30 sks"],
        8: ["144 sks", "138 sks", "bahasa inggris"],
    }
    required = checks.get(idx, [])
    a = answer.lower()
    return [kw for kw in required if kw not in a]


# ══════════════════════════════════════════════
# RESUME — load prior progress
# ══════════════════════════════════════════════

def _load_phase1_state():
    """Load O_PHASE1 and determine which baseline/agentic idxes are done.

    Returns:
        Tuple of (phase1_data_dict or None, baseline_done_set, agentic_done_set).
    """
    data = safe_load(O_PHASE1)
    if data is None:
        return None, set(), set()

    baseline_done = {r["idx"] for r in data.get("baseline", [])}

    run_map = data.get("run_map", {})
    agentic_runs = data.get("agentic_runs", [])
    agentic_done = set()
    for idx_str, run_spec in run_map.items():
        idx = int(idx_str)
        start, count = run_spec
        if start + count <= len(agentic_runs):
            agentic_done.add(idx)

    return data, baseline_done, agentic_done


# ══════════════════════════════════════════════
# STATE MANAGEMENT (atexit-safe)
# ══════════════════════════════════════════════

_state = {
    "phase1_complete": False,
    "baseline": None,
    "agentic_runs": None,
    "run_map": None,
    "phase2_done": set(),
}


def _atexit_save():
    if _state.get("phase1_complete") or _state.get("phase2_done"):
        atomic_write({
            "phase1_complete": _state.get("phase1_complete", False),
            "baseline_complete": _state.get("baseline") is not None,
            "agentic_complete": _state.get("agentic_runs") is not None,
            "phase2_done": sorted(_state.get("phase2_done", set())),
        }, O_PHASE1 + ".state")


atexit.register(_atexit_save)


# ══════════════════════════════════════════════
# PHASE 1 — Pipeline execution
# ══════════════════════════════════════════════

def run_baseline(questions, retriever, llm, existing=None, skip=None,
                 phase1_data=None, o_phase1=None):
    results = list(existing) if existing else []
    skip = skip or set()
    for idx, q in enumerate(questions):
        if idx in skip:
            console.print(f"  [{idx}] [dim]Baseline... SKIP (resume)[/]")
            continue
        t0 = time.time()
        try:
            out = tpd_retry_call(
                conventional_rag, q["question"], retriever, llm,
                label=f"baseline_{idx}",
            )
            elapsed = time.time() - t0
            kw = check_complete(idx, out["answer"])
            results.append({
                "idx": idx, "question": q["question"], "ground_truth": q["ground_truth"],
                "answer": out["answer"], "contexts": out.get("contexts", []),
                "sources": out.get("sources", []),
                "kw_missing": kw,
            })
            tag = _status_tag(not kw)
            rest = f"  [{elapsed:.0f}s]"
            if kw:
                rest += Text(f'  missing={kw}', style='dim').plain
            console.print(f"  [{idx}] Baseline...  ", tag, rest)
        except Exception as e:
            console.print(f"  [{idx}] Baseline...  [bold red]FAIL[/] after {MAX_RETRIES} retries: {e}")
            results.append({
                "idx": idx, "question": q["question"], "ground_truth": q["ground_truth"],
                "answer": f"[PIPELINE ERROR] {e}", "contexts": [], "sources": [],
                "kw_missing": [],
            })
        # Checkpoint after each idx
        if phase1_data is not None and o_phase1 is not None:
            phase1_data["baseline"] = results
            atomic_write(phase1_data, o_phase1)
    return results


def run_agentic(questions, agent_fn, existing_runs=None, existing_run_map=None, skip=None,
                phase1_data=None, o_phase1=None):
    all_runs = list(existing_runs) if existing_runs else []
    run_map = dict(existing_run_map) if existing_run_map else {}
    skip = skip or set()
    for idx, q in enumerate(questions):
        if idx in skip:
            console.print(f"  [{idx}] [dim]Agentic... SKIP (resume)[/]")
            continue
        n_runs = 3 if idx in MAJORITY_IDXS else 1
        start = len(all_runs)
        run_map[str(idx)] = (start, n_runs)
        for ri in range(n_runs):
            label_parts = f"({ri+1}/{n_runs})" if n_runs > 1 else ""
            t0 = time.time()
            try:
                out = tpd_retry_call(agent_fn, q["question"], label=f"agentic_{idx}_{ri}")
                elapsed = time.time() - t0
                it = out.get("iterations", 0)
                kw = check_complete(idx, out["answer"])
                all_runs.append({
                    "idx": idx, "question": q["question"], "ground_truth": q["ground_truth"],
                    "answer": out["answer"], "contexts": out.get("contexts", []),
                    "iterations": it,
                    "previous_queries": out.get("previous_queries", []),
                    "sub_questions": out.get("sub_questions", []),
                    "sub_answers": out.get("sub_answers", []),
                    "kw_missing": kw,
                })
                tag = _status_tag(not kw)
                queries = out.get("previous_queries", [])
                q_short = [qry[:45] for qry in queries]
                rest = f"  [{elapsed:.0f}s]  iter={it}"
                if kw:
                    rest += f"  missing={kw}"
                if q_short:
                    rest += f"  queries={q_short}"
                console.print(f"  [{idx}] Agentic {label_parts}  ", tag, rest)
            except Exception as e:
                console.print(f"  [{idx}] Agentic {label_parts}  [bold red]FAIL[/] after {MAX_RETRIES} retries: {e}")
                all_runs.append({
                    "idx": idx, "question": q["question"], "ground_truth": q["ground_truth"],
                    "answer": f"[PIPELINE ERROR] {e}", "contexts": [],
                    "iterations": -1, "previous_queries": [], "sub_questions": [], "sub_answers": [],
                    "kw_missing": [],
                })
        # Checkpoint after this idx completes (all runs done)
        if phase1_data is not None and o_phase1 is not None:
            phase1_data["agentic_runs"] = all_runs
            phase1_data["run_map"] = run_map
            atomic_write(phase1_data, o_phase1)
    return all_runs, run_map


def phase1(questions):
    # Resume: check if prior partial data exists
    phase1_data, baseline_done, agentic_done = _load_phase1_state()

    console.print()
    _welcome_banner(baseline_done, agentic_done)
    if phase1_data is not None:
        console.print(f"[yellow]Resume mode:[/] {len(baseline_done)}/9 baseline, "
                      f"{len(agentic_done)}/9 agentic idxes done "
                      f"[dim]({sorted(baseline_done)})[/]")
    else:
        phase1_data = {}

    console.print("\n[bold cyan]Setting up components...[/]")
    llm, retriever, _ = setup_pipeline_components()
    console.print("[bold cyan]Building agentic graph...[/]")
    agent_fn = build_agentic_rag(retriever, llm)

    t0_phase = time.time()

    console.print(f"\n[bold]── Baseline ({len(baseline_done)}/9 done) {'─' * 30}[/]")
    bl_existing = phase1_data.get("baseline", [])
    baseline = run_baseline(questions, retriever, llm,
                            existing=bl_existing, skip=baseline_done,
                            phase1_data=phase1_data, o_phase1=O_PHASE1)
    phase1_data["baseline"] = baseline
    _state["baseline"] = baseline

    console.print(f"\n[bold]── Agentic ({len(agentic_done)}/9 done) {'─' * 30}[/]")
    ar_existing = phase1_data.get("agentic_runs", [])
    ar_run_map = phase1_data.get("run_map", {})
    agentic_runs, run_map = run_agentic(
        questions, agent_fn,
        existing_runs=ar_existing, existing_run_map=ar_run_map,
        skip=agentic_done,
        phase1_data=phase1_data, o_phase1=O_PHASE1,
    )
    phase1_data["agentic_runs"] = agentic_runs
    phase1_data["run_map"] = run_map
    _state["agentic_runs"] = agentic_runs
    _state["run_map"] = run_map
    _state["phase1_complete"] = True

    elapsed_phase = time.time() - t0_phase
    console.print(f"\n[bold green]Phase 1 complete[/] [dim]({elapsed_phase/60:.1f} min)[/]")
    console.print(_results_table(baseline, agentic_runs, run_map))
    console.print(f"[dim]Saved to {O_PHASE1}[/]")
    return phase1_data


# ══════════════════════════════════════════════
# PHASE 2 — RAGAS scoring
# ══════════════════════════════════════════════

def extract_ragas(per_q_scores, all_runs, run_map):
    """Destructure flat RAGAS scores into per-question + majority-vote."""
    questions_out = []
    overall_data = {m: [] for m in RAGAS_METRICS}
    majority = {}

    for idx_str in sorted(run_map.keys(), key=int):
        idx = int(idx_str)
        start, count = run_map[idx_str]
        run_scores = per_q_scores[start : start + count]
        run_data = all_runs[start : start + count]

        if count == 1:
            scores = run_scores[0]
            rd = run_data[0]
            questions_out.append({
                "idx": idx, "question": rd["question"], "ground_truth": rd["ground_truth"],
                "answer": rd["answer"], "contexts": rd["contexts"],
                "iterations": rd.get("iterations", 0),
                "previous_queries": rd.get("previous_queries", []),
                "sub_questions": rd.get("sub_questions", []),
                "ragas": {m: scores.get(m) for m in RAGAS_METRICS},
            })
            for m in RAGAS_METRICS:
                v = scores.get(m)
                if v is not None:
                    overall_data[m].append(v)
        else:
            by_metric = {m: [] for m in RAGAS_METRICS}
            for rs in run_scores:
                for m in RAGAS_METRICS:
                    v = rs.get(m)
                    if v is not None:
                        by_metric[m].append(v)
            summary = {}
            for m in RAGAS_METRICS:
                vals = by_metric[m]
                if vals:
                    summary[m] = {
                        "scores": vals,
                        "mean": round(mean(vals), 4),
                        "std": round(stdev(vals), 4) if len(vals) > 1 else 0.0,
                        "min": round(min(vals), 4),
                        "max": round(max(vals), 4),
                    }
                    overall_data[m].append(summary[m]["mean"])
                else:
                    summary[m] = {"scores": [], "mean": None, "std": None}

            majority[idx] = {
                "runs": [
                    {
                        "answer": rd["answer"], "contexts": rd["contexts"],
                        "iterations": rd.get("iterations"),
                        "previous_queries": rd.get("previous_queries", []),
                        "sub_questions": rd.get("sub_questions", []),
                        "ragas": {m: run_scores[ri].get(m) for m in RAGAS_METRICS},
                    }
                    for ri, rd in enumerate(run_data)
                ],
                "summary": summary,
            }

            iters = [rd["iterations"] for rd in run_data
                     if isinstance(rd.get("iterations"), (int, float)) and rd["iterations"] >= 0]
            questions_out.append({
                "idx": idx, "question": run_data[0]["question"],
                "ground_truth": run_data[0]["ground_truth"],
                "answer_ref": run_data[0]["answer"],
                "contexts_ref": run_data[0]["contexts"],
                "iterations_avg": round(mean(iters), 1) if iters else None,
                "ragas": {m: {"mean": summary[m]["mean"], "std": summary[m]["std"],
                              "scores": summary[m]["scores"]} for m in summary},
            })

    overall = {m: round(mean(overall_data[m]), 4) for m in RAGAS_METRICS if overall_data[m]}
    return overall, questions_out, majority


def build_config():
    from src.ingest import CHUNKING_CONFIG, COLLECTION_NAME, load_chroma
    try:
        vs = load_chroma()
        total_chunks = vs._collection.count()
    except Exception:
        total_chunks = "unknown"
    return {
        "collection_name": COLLECTION_NAME,
        "total_chunks": total_chunks,
        "chunking_config": CHUNKING_CONFIG,
        "retriever_k": 3,
        "dataset": "data/eval/eval_questions.jsonl (9 questions)",
        "timestamp": datetime.now().isoformat(),
        "majority_vote_idxs": sorted(MAJORITY_IDXS),
        "ragas_metrics": RAGAS_METRICS,
        "llm_pipeline": "Groq openai/gpt-oss-120b",
        "llm_ragas": "Gemini via LiteLLM (get_ragas_llm)",
    }


def _is_valid_run(r: dict) -> bool:
    return r.get("contexts") and len(r["contexts"]) > 0 \
       and r.get("answer") and not r["answer"].startswith("[PIPELINE ERROR]")


def _avg_from_map(scores_map: dict) -> dict:
    by_metric = defaultdict(list)
    for scores in scores_map.values():
        for m in RAGAS_METRICS:
            v = scores.get(m)
            if v is not None:
                by_metric[m].append(v)
    return {m: round(mean(vals), 4) for m, vals in by_metric.items() if vals}


def _save_phase2_state(**kwargs):
    atomic_write(kwargs, O_PHASE2_STATE)


def phase2(questions, phase1_data):
    console.print(Panel('[bold]Phase 2: RAGAS SCORING[/]', border_style='green', padding=(1, 2)))

    baseline = phase1_data["baseline"]
    agentic_runs = phase1_data["agentic_runs"]
    run_map = phase1_data["run_map"]

    # ── Resume ──
    state = safe_load(O_PHASE2_STATE)
    if state and state.get("complete"):
        console.print("[green]Phase 2 already complete.[/]")
        return

    bl_done_pos = set(state.get("bl_done_pos", [])) if state else set()
    bl_map = {int(k): v for k, v in state.get("bl_map", {}).items()} if state else {}
    ar_done_pos = set(state.get("ar_done_pos", [])) if state else set()
    ar_scores = state.get("ar_scores", {}) if state else {}

    # ══════════════════════════════════════
    # BASELINE (per-question)
    # ══════════════════════════════════════
    bl_valid = [r for r in baseline if _is_valid_run(r)]
    console.print(f"\n[bold]── Scoring Baseline ({len(bl_done_pos)}/{len(bl_valid)} done)[/]")

    for bi, r in enumerate(bl_valid):
        if bi in bl_done_pos:
            console.print(f"  [{r['idx']}] [dim]Baseline... SKIP (resume)[/]")
            continue
        t0 = time.time()
        try:
            _, per_q = compute_ragas_metrics([r])
            bl_map[r["idx"]] = per_q[0]
            elapsed = time.time() - t0
            vals = [v for v in per_q[0].values() if v is not None]
            avg = round(mean(vals), 4) if vals else 0
            color = 'green' if avg >= 0.7 else ('yellow' if avg >= 0.5 else 'red')
            console.print(f"  [{r['idx']}] Baseline  [{elapsed:.0f}s]  [{color}]avg={avg:.4f}[/]")
        except Exception as e:
            console.print(f"  [{r['idx']}] Baseline... [bold red]FAIL[/] after [{time.time()-t0:.0f}s]: {e}")
        bl_done_pos.add(bi)
        _save_phase2_state(bl_done_pos=sorted(bl_done_pos), bl_map=bl_map,
                           ar_done_pos=sorted(ar_done_pos), ar_scores=ar_scores,
                           complete=False)

    # Attach baseline RAGAS to entries
    for r in baseline:
        r["ragas"] = {m: bl_map.get(r["idx"], {}).get(m) for m in RAGAS_METRICS}

    bl_avg = _avg_from_map(bl_map)
    if bl_avg:
        avg_line = ' | '.join(f"{m}={v:.4f}" for m, v in bl_avg.items())
        console.print(f"\n[dim]Baseline overall: {avg_line}[/]")

    # ══════════════════════════════════════
    # AGENTIC (per-question)
    # ══════════════════════════════════════
    valid_ar = []
    valid_idx_map = []
    for i, r in enumerate(agentic_runs):
        if _is_valid_run(r):
            valid_ar.append(r)
            valid_idx_map.append(i)

    console.print(f"\n[bold]── Scoring Agentic ({len(ar_done_pos)}/{len(valid_ar)} done)[/]")
    for vi, (ar, orig_i) in enumerate(zip(valid_ar, valid_idx_map)):
        if vi in ar_done_pos:
            console.print(f"  [{ar['idx']}] [dim]Agentic... SKIP (resume)[/]")
            continue
        t0 = time.time()
        try:
            _, per_q = compute_ragas_metrics([ar])
            ar_scores[str(orig_i)] = per_q[0]
            elapsed = time.time() - t0
            vals = [v for v in per_q[0].values() if v is not None]
            avg = round(mean(vals), 4) if vals else 0
            color = 'green' if avg >= 0.7 else ('yellow' if avg >= 0.5 else 'red')
            console.print(f"  [{ar['idx']}] Agentic   [{elapsed:.0f}s]  [{color}]avg={avg:.4f}[/]")
        except Exception as e:
            console.print(f"  [{ar['idx']}] Agentic... [bold red]FAIL[/] after [{time.time()-t0:.0f}s]: {e}")
        ar_done_pos.add(vi)
        _save_phase2_state(bl_done_pos=sorted(bl_done_pos), bl_map=bl_map,
                           ar_done_pos=sorted(ar_done_pos), ar_scores=ar_scores,
                           complete=False)

    full_scores = [ar_scores.get(str(i), {}) for i in range(len(agentic_runs))]
    ar_overall, ar_questions, majority_details = extract_ragas(full_scores, agentic_runs, run_map)

    # --- Print comparison ---
    if bl_avg and ar_overall:
        print_comparison(bl_avg, ar_overall)

    # --- Build final output ---
    output = {
        "config": build_config(),
        "baseline": {
            "overall_metrics": bl_avg if bl_avg else {},
            "questions": [
                {
                    "idx": r["idx"], "question": r["question"],
                    "ground_truth": r["ground_truth"], "answer": r["answer"],
                    "contexts": r.get("contexts", []), "sources": r.get("sources", []),
                    "kw_missing": r.get("kw_missing", []),
                    "ragas": r.get("ragas", {}),
                }
                for r in baseline
            ],
        },
        "agentic": {
            "overall_metrics": ar_overall,
            "questions": ar_questions,
            "majority_vote": majority_details,
        },
    }

    atomic_write(output, O_FINAL)
    _save_phase2_state(bl_done_pos=sorted(bl_done_pos), bl_map=bl_map,
                       ar_done_pos=sorted(ar_done_pos), ar_scores=ar_scores,
                       complete=True)
    _state["phase2_done"].add("ragas")

    console.print(f"\n[bold green]Results saved to[/] {O_FINAL}")

    # Per-question summary table
    console.print(f"\n[bold]── Per-question RAGAS scores[/]")
    for aq in ar_questions:
        idx = aq["idx"]
        if idx in MAJORITY_IDXS:
            parts = []
            for m in RAGAS_METRICS:
                d = aq["ragas"].get(m, {})
                if d.get("mean") is not None:
                    parts.append(f"{m}={d['mean']:.4f}±{d['std']:.4f}")
        else:
            parts = []
            for m in RAGAS_METRICS:
                v = aq["ragas"].get(m)
                if v is not None:
                    parts.append(f"{m}={v:.4f}")
        console.print(f"  [{idx}] {' | '.join(parts)}")


# ══════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════

def main():
    parser = argparse.ArgumentParser(description="Final evaluation")
    parser.add_argument("--phase", type=int, choices=[1, 2], default=None,
                        help="Run only Phase 1 (pipeline) or Phase 2 (RAGAS). Default: both.")
    args = parser.parse_args()

    phase_label = {None: "1+2", 1: "1 only", 2: "2 only"}[args.phase]
    console.print(Panel(
        Text.from_markup(
            f'[bold]Pipeline[/] : Conventional + Agentic (rebuild ChromaDB 269 chunks)\n'
            f'[bold]LangSmith[/] : disabled\n'
            f'[bold]Phase[/]    : {phase_label}\n'
            f'[bold]Resume[/]   : otomatis (load state dari phase1.json)'
        ),
        title='[bold]NPU RAG SKRIPSI — FINAL EVALUATION[/]',
        border_style='cyan',
        padding=(1, 2),
    ))

    questions = load_eval_dataset()
    console.print(f"[dim]Loaded {len(questions)} eval questions (idx 0..{len(questions)-1})[/]\n")

    if args.phase == 2:
        phase1_data = safe_load(O_PHASE1)
        if phase1_data is None:
            console.print(f"[bold red]ERROR:[/] {O_PHASE1} not found. Run Phase 1 first.")
            sys.exit(1)
        console.print(f"[dim]Loaded Phase 1 data ({len(phase1_data.get('baseline', []))} baseline, "
                      f"{len(phase1_data.get('agentic_runs', []))} agentic runs)[/]")
        phase2(questions, phase1_data)
        return

    if args.phase == 1 or args.phase is None:
        phase1_data = phase1(questions)

    if args.phase is None:
        phase2(questions, phase1_data)


if __name__ == "__main__":
    t0 = time.time()
    try:
        main()
    finally:
        _atexit_save()
    console.print(f"\n[bold]Total: {(time.time() - t0)/60:.1f} min[/]")
