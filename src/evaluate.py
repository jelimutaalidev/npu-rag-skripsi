"""RAGAS (primary) + LangSmith (secondary) evaluation pipeline for comparing conventional and agentic RAG.

Primary evaluation flow (RAGAS):
1. Run pipeline on all eval questions
2. Compute RAGAS metrics: faithfulness, answer_relevancy, context_precision, context_recall, answer_correctness
3. Save results to data/results/{conventional,agentic}/ for notebook visualization

Secondary evaluation flow (LangSmith):
1. Load JSONL eval data -> create LangSmith dataset
2. Define target functions compatible with evaluate()
3. Run evaluate() with LLM-as-judge evaluators (correctness, relevance, groundedness)
4. Traces uploaded to LangSmith for observability
"""
import os
import sys
import json
import random
import argparse
import asyncio
import warnings
import numpy as np
from pathlib import Path
from dotenv import load_dotenv

# Suppress harmless asyncio cleanup warnings on Windows
warnings.filterwarnings("ignore", category=RuntimeWarning, module="asyncio")
warnings.filterwarnings("ignore", message="coroutine.*was never awaited")


class _AsyncioErrorFilter:
    """Filter that suppresses known harmless asyncio cleanup error blocks on stderr.

    These errors occur during Python interpreter shutdown when LiteLLM background
    async tasks try to cleanup after the event loop is closed. They are harmless
    and do not affect evaluation results.

    The filter works by buffering stderr output and only flushing blocks that
    do not contain known suppression patterns.
    """

    _SUPPRESS_PATTERNS = (
        "Fatal error on SSL transport",
        "Event loop is closed",
        "'NoneType' object has no attribute 'send'",
        "coroutine 'Logging.async_success_handler' was never awaited",
        "RuntimeWarning: Enable tracemalloc",
        "Exception ignored in: <function _SSLProtocolTransport.__del__",
        "AttributeError: 'NoneType' object has no attribute 'send'",
    )

    def __init__(self, original_stderr):
        self._original = original_stderr
        self._buffer = ""
        self._in_traceback = False
        self._traceback_lines = []
        self._suppress_current_block = False

    def write(self, text: str) -> int:
        self._buffer += text
        lines = self._buffer.split("\n")
        self._buffer = lines[-1]  # Keep incomplete last line

        for line in lines[:-1]:
            # Check if this line starts a new traceback block
            if line.startswith(("Traceback (most recent call last):", "Exception ignored in:")):
                self._in_traceback = True
                self._traceback_lines = [line]
                self._suppress_current_block = False
                continue

            if self._in_traceback:
                self._traceback_lines.append(line)
                if any(p in line for p in self._SUPPRESS_PATTERNS):
                    self._suppress_current_block = True
                # End of traceback block: empty line or new non-indented line
                if line == "" or (line and not line.startswith(" ") and not line.startswith("  File") and "Traceback" not in line and "Exception" not in line):
                    if not self._suppress_current_block:
                        for tl in self._traceback_lines:
                            self._original.write(tl + "\n")
                    self._in_traceback = False
                    self._traceback_lines = []
                    self._suppress_current_block = False
                    # If this line triggered end, process it normally
                    if line and not self._in_traceback:
                        self._original.write(line + "\n")
            else:
                # Normal line — check if it matches suppression
                if not any(p in line for p in self._SUPPRESS_PATTERNS):
                    self._original.write(line + "\n")

        return len(text)

    def flush(self):
        if self._in_traceback and self._traceback_lines:
            if not self._suppress_current_block:
                for tl in self._traceback_lines:
                    self._original.write(tl + "\n")
        if self._buffer:
            if not any(p in self._buffer for p in self._SUPPRESS_PATTERNS):
                self._original.write(self._buffer)
            self._buffer = ""
        self._original.flush()

    def __getattr__(self, name):
        return getattr(self._original, name)


sys.stderr = _AsyncioErrorFilter(sys.stderr)

# Add project root to sys.path so src imports work when running this script directly
project_root = Path(__file__).resolve().parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

load_dotenv()

random.seed(42)
np.random.seed(42)


def load_eval_dataset(path: str = "data/eval/eval_questions.jsonl") -> list[dict]:
    """Load evaluation questions from JSONL file.

    Args:
        path: Path to JSONL file.

    Returns:
        List of dicts with 'question' and 'ground_truth' keys.
    """
    questions = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and line.startswith("{"):
                questions.append(json.loads(line))

    if not questions:
        raise ValueError(f"Eval dataset at {path} is empty")

    return questions


def create_langsmith_dataset(
    questions: list[dict],
    dataset_name: str = "npu-rag-eval",
):
    """Create a LangSmith dataset from eval questions.

    Args:
        questions: List of dicts with 'question' and 'ground_truth'.
        dataset_name: Name for the LangSmith dataset.

    Returns:
        LangSmith dataset object.
    """
    from langsmith import Client

    client = Client()

    # Check if dataset already exists
    try:
        existing = client.read_dataset(dataset_name=dataset_name)
        print(f"Using existing LangSmith dataset: {dataset_name}")
        return existing
    except Exception:
        pass

    # Create dataset with LangSmith schema:
    # inputs: {"question": ...}
    # outputs: {"answer": ...} (ground truth)
    examples = [
        {
            "inputs": {"question": q["question"]},
            "outputs": {"answer": q["ground_truth"]},
        }
        for q in questions
    ]

    dataset = client.create_dataset(
        dataset_name=dataset_name,
        description="NPU Academic Handbook RAG evaluation questions",
    )
    client.create_examples(dataset_id=dataset.id, examples=examples)
    print(f"Created LangSmith dataset: {dataset_name} with {len(examples)} examples")
    return dataset


def get_evaluators():
    """Get list of LangSmith evaluators for RAG evaluation."""
    from src.evaluators import correctness, relevance, groundedness

    return [correctness, relevance, groundedness]


def setup_pipeline_components():
    """Initialize shared pipeline components (LLM, retriever, embeddings)."""
    from src.ingest import load_chroma, get_embeddings
    from langchain_groq import ChatGroq
    from langchain_core.rate_limiters import InMemoryRateLimiter

    rpm_limiter = InMemoryRateLimiter(
        requests_per_second=30 / 60,
        check_every_n_seconds=0.1,
        max_bucket_size=30,
    )

    llm = ChatGroq(model="openai/gpt-oss-120b", temperature=0, rate_limiter=rpm_limiter)
    embeddings = get_embeddings()
    vector_store = load_chroma()
    retriever = vector_store.as_retriever(search_kwargs={"k": 3})

    return llm, retriever, embeddings


def run_langsmith_evaluation(
    target_fn,
    dataset_name: str,
    evaluators: list,
    experiment_prefix: str,
    max_concurrency: int = 2,
    upload_results: bool = True,
):
    """Run a LangSmith evaluate() experiment.

    Uses sync evaluate() because both RAG pipelines use sync LLM calls
    (llm.invoke, agent.invoke). Async aevaluate() requires an async target
    function and will fail with sync targets.

    Args:
        target_fn: Target function compatible with evaluate().
        dataset_name: LangSmith dataset name.
        evaluators: List of evaluator functions.
        experiment_prefix: Prefix for the experiment name.
        max_concurrency: Max concurrent evaluation threads.
        upload_results: Whether to upload results to LangSmith.

    Returns:
        ExperimentResults object from evaluate().
    """
    from langsmith import evaluate

    experiment_results = evaluate(
        target_fn,
        data=dataset_name,
        evaluators=evaluators,
        experiment_prefix=experiment_prefix,
        max_concurrency=max_concurrency,
        upload_results=upload_results,
        metadata={
            "models": "groq:openai/gpt-oss-120b",
            "pipeline": experiment_prefix,
        },
    )
    return experiment_results


def compute_ragas_metrics(results: list[dict]) -> dict:
    """Compute RAGAS metrics for a set of results (local evaluation layer).

    Uses async ascore() for each metric because the RAGAS LLM (via LiteLLM
    acompletion) is an async client. Each metric has a different ascore()
    signature in RAGAS 0.2+.

    Metrics and their required parameters:
    - faithfulness: user_input, response, retrieved_contexts
    - answer_relevancy: user_input, response
    - context_precision: user_input, reference, retrieved_contexts
    - context_recall: user_input, retrieved_contexts, reference
    - answer_correctness: user_input, response, reference
    """
    from ragas.metrics.collections import (
        Faithfulness,
        AnswerRelevancy,
        ContextPrecision,
        ContextRecall,
        AnswerCorrectness,
    )

    ragas_llm = get_ragas_llm()
    ragas_embeddings = get_ragas_embeddings()

    metrics = [
        Faithfulness(llm=ragas_llm),
        AnswerRelevancy(llm=ragas_llm, embeddings=ragas_embeddings),
        ContextPrecision(llm=ragas_llm),
        ContextRecall(llm=ragas_llm),
        AnswerCorrectness(llm=ragas_llm, embeddings=ragas_embeddings),
    ]

    scores = {m.name: [] for m in metrics}

    def _compute_one(metric, r):
        if isinstance(metric, Faithfulness):
            return asyncio.run(metric.ascore(
                user_input=r["question"],
                response=r["answer"],
                retrieved_contexts=r["contexts"],
            ))
        if isinstance(metric, AnswerRelevancy):
            return asyncio.run(metric.ascore(
                user_input=r["question"],
                response=r["answer"],
            ))
        if isinstance(metric, ContextPrecision):
            return asyncio.run(metric.ascore(
                user_input=r["question"],
                reference=r["ground_truth"],
                retrieved_contexts=r["contexts"],
            ))
        if isinstance(metric, ContextRecall):
            return asyncio.run(metric.ascore(
                user_input=r["question"],
                retrieved_contexts=r["contexts"],
                reference=r["ground_truth"],
            ))
        if isinstance(metric, AnswerCorrectness):
            return asyncio.run(metric.ascore(
                user_input=r["question"],
                response=r["answer"],
                reference=r["ground_truth"],
            ))
        return None

    for i, r in enumerate(results):
        print(f"  Scoring sample {i+1}/{len(results)}...")
        for metric in metrics:
            score_value = None
            try:
                result = _compute_one(metric, r)
                if result is not None:
                    score_value = result.value if hasattr(result, 'value') else result
            except Exception as e:
                error_msg = str(e)
                if "rate_limit" in error_msg.lower() or "RateLimitError" in error_msg:
                    import time
                    import re
                    wait_match = re.search(r'(\d+\.?\d*)s', error_msg)
                    wait_time = float(wait_match.group(1)) + 3 if wait_match else 10
                    print(f"    Rate limit on {metric.name}, waiting {wait_time:.0f}s...")
                    time.sleep(wait_time)
                    try:
                        result = _compute_one(metric, r)
                        if result is not None:
                            score_value = result.value if hasattr(result, 'value') else result
                    except Exception as e2:
                        print(f"    Warning: {metric.name} failed after retry: {e2}")
                else:
                    print(f"    Warning: {metric.name} failed for sample {i+1}: {e}")

            scores[metric.name].append(score_value)
            if score_value is not None:
                print(f"    {metric.name}: {score_value:.4f}")
            import time
            time.sleep(5)

    averages = {name: sum(v for v in vals if v is not None) / len([v for v in vals if v is not None])
                for name, vals in scores.items() if any(v is not None for v in vals)}
    per_question = []
    for i in range(len(results)):
        per_question.append({
            name: scores[name][i] for name in scores
        })
    return averages, per_question


# Flexible TPM limit for RAGAS evaluator.
# Set to None for unlimited, or set a value (e.g., 4_000_000) to enable tracking.
RAGAS_TPM_LIMIT = 250_000


def get_ragas_llm():
    """Create RAGAS LLM using llm_factory with Gemini via LiteLLM (async).

    Uses gemini-3.1-flash-lite which supports structured output (json_schema).
    This model is used ONLY for RAGAS metrics evaluation, not for the RAG pipeline.

    Uses litellm.acompletion (async) because RAGAS 0.2+ collections metrics
    require an async InstructorLLM.

    Rate limiting: 15 RPM via InMemoryRateLimiter.
    TPM tracking: flexible — enabled only when RAGAS_TPM_LIMIT is set (default: unlimited).
    Inherits from InstructorBaseRagasLLM to pass RAGAS collections validation.
    """
    import threading
    import time as time_module
    import asyncio

    from ragas.llms.base import InstructorBaseRagasLLM, InstructorTypeVar
    from ragas.llms import llm_factory
    from langchain_core.rate_limiters import InMemoryRateLimiter
    import litellm

    litellm.api_key = os.environ.get("GOOGLE_API_KEY")
    # Do NOT set api_base — use native Gemini endpoint for complex schema support

    raw_llm = llm_factory(
        "gemini/gemini-3.1-flash-lite",
        provider="litellm",
        client=litellm.acompletion,
        temperature=0,
        max_tokens=8192,
    )

    rpm_limiter = InMemoryRateLimiter(
        requests_per_second=10 / 60,
        check_every_n_seconds=0.1,
        max_bucket_size=10,
    )

    _tpm_state = {
        'tokens': 0,
        'reset': time_module.time(),
        'lock': threading.Lock(),
        'limit': RAGAS_TPM_LIMIT,
    }

    class RateLimitedInstructorLLM(InstructorBaseRagasLLM):
        is_async = True

        async def agenerate(
            self, prompt: str, response_model: type[InstructorTypeVar]
        ) -> InstructorTypeVar:
            rpm_limiter.acquire()

            if _tpm_state['limit'] is not None:
                with _tpm_state['lock']:
                    now = time_module.time()
                    if now - _tpm_state['reset'] >= 60:
                        _tpm_state['reset'] = now
                        _tpm_state['tokens'] = 0

                    if _tpm_state['tokens'] >= _tpm_state['limit']:
                        wait = 60 - (now - _tpm_state['reset']) + 2
                        if wait > 0:
                            time_module.sleep(wait)
                        _tpm_state['reset'] = time_module.time()
                        _tpm_state['tokens'] = 0

            result = await raw_llm.agenerate(prompt, response_model)

            if _tpm_state['limit'] is not None:
                try:
                    total = 0
                    if hasattr(result, 'usage') and result.usage:
                        total = getattr(result.usage, 'total_tokens', 0) or 0
                    if total == 0:
                        total = 300
                except Exception:
                    total = 300

                with _tpm_state['lock']:
                    _tpm_state['tokens'] += total

            return result

        def generate(
            self, prompt: str, response_model: type[InstructorTypeVar]
        ) -> InstructorTypeVar:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                return loop.run_until_complete(
                    self.agenerate(prompt, response_model)
                )
            finally:
                loop.close()
                asyncio.set_event_loop(None)

    return RateLimitedInstructorLLM()


def get_ragas_embeddings():
    """Create RAGAS embeddings using HuggingFace Inference API (no local download).

    Uses use_api=True to call HF Inference API remotely instead of downloading
    the 2.27 GB model locally via sentence-transformers.
    """
    from ragas.embeddings import HuggingFaceEmbeddings

    return HuggingFaceEmbeddings(
        model="BAAI/bge-m3",
        use_api=True,
        api_key=os.environ.get("HF_TOKEN"),
    )


def load_existing_results(path: str) -> list[dict]:
    """Load previously saved results from JSONL file for incremental evaluation.

    Args:
        path: Directory containing results.jsonl.

    Returns:
        List of previously saved result dicts, or empty list if file doesn't exist.
    """
    results_path = os.path.join(path, "results.jsonl")
    if not os.path.exists(results_path):
        return []

    results = []
    with open(results_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                results.append(json.loads(line))
    return results


def load_saved_metrics(path: str, expected_count: int) -> dict | None:
    """Load previously saved metrics from summary.json if data hasn't changed.

    Avoids redundant RAGAS recomputation when no new results were added.

    Args:
        path: Directory containing summary.json.
        expected_count: Expected number of questions (length of existing results).

    Returns:
        Metrics dict if summary.json exists and count matches, else None.
    """
    summary_path = os.path.join(path, "summary.json")
    if not os.path.exists(summary_path):
        return None
    try:
        with open(summary_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if data.get("num_questions") == expected_count:
            return data.get("metrics")
    except (json.JSONDecodeError, KeyError):
        pass
    return None


def save_results(results: list[dict], metrics: dict, path: str):
    """Save results and metrics to JSONL and summary JSON with incremental append.

    New results are appended to existing results.jsonl (if any), enabling
    incremental evaluation where you can run one question at a time and
    accumulate results across multiple runs.

    Args:
        results: New results to append.
        metrics: RAGAS metrics computed from all results.
        path: Directory to save results in.
    """
    os.makedirs(path, exist_ok=True)

    results_path = os.path.join(path, "results.jsonl")

    # Load existing results for incremental append
    existing_results = load_existing_results(path)

    # Deduplicate by question text (avoid double-counting if same question is re-run)
    existing_questions = {r["question"] for r in existing_results}
    new_results = [r for r in results if r["question"] not in existing_questions]

    # Append new results
    with open(results_path, "a", encoding="utf-8") as f:
        for r in new_results:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    # Total count includes both existing and new
    total_count = len(existing_results) + len(new_results)

    summary_path = os.path.join(path, "summary.json")
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump({"metrics": metrics, "num_questions": total_count}, f, indent=2)

    if new_results:
        print(f"Appended {len(new_results)} new result(s) to {results_path}")
    else:
        print(f"No new results to append (all questions already evaluated)")
    print(f"Total results: {total_count}")
    print(f"Summary saved to {summary_path}")


def run_conventional_pipeline(questions, retriever, llm):
    """Run conventional RAG pipeline and collect results for RAGAS."""
    from src.conventional_rag import conventional_rag

    print("\n=== Running Conventional RAG ===")
    results = []
    for i, q in enumerate(questions):
        print(f"  [{i+1}/{len(questions)}] {q['question']}")
        result = conventional_rag(q["question"], retriever, llm)
        results.append({
            "question": q["question"],
            "answer": result["answer"],
            "contexts": result["contexts"],
            "sources": result.get("sources", []),
            "ground_truth": q["ground_truth"],
        })
    return results


def run_agentic_pipeline(questions, retriever, llm):
    """Run agentic RAG pipeline and collect results for RAGAS."""
    from src.agentic_rag import build_agentic_rag

    print("\n=== Running Agentic RAG ===")
    agentic_fn = build_agentic_rag(retriever, llm)
    results = []
    for i, q in enumerate(questions):
        print(f"  [{i+1}/{len(questions)}] {q['question']}")
        result = agentic_fn(q["question"])
        results.append({
            "question": q["question"],
            "answer": result["answer"],
            "contexts": result["contexts"],
            "sources": result.get("sources", []),
            "ground_truth": q["ground_truth"],
            "num_steps": result.get("num_steps", 0),
            "tool_calls": result.get("tool_calls", []),
            "iterations": result.get("iterations", 0),
            "previous_queries": result.get("previous_queries", []),
        })
    return results


def print_comparison(conv_metrics, agent_metrics):
    """Print comparison table."""
    print("\n=== COMPARISON ===")
    print(f"{'Metric':<25} {'Conventional':>12} {'Agentic':>12}")
    print("-" * 50)
    for metric in conv_metrics:
        print(f"{metric:<25} {conv_metrics[metric]:>12.4f} {agent_metrics[metric]:>12.4f}")


def main():
    """Run full evaluation: RAGAS metrics (primary) + LangSmith experiments (secondary).

    RAGAS is the primary evaluation layer, computing faithfulness, answer_relevancy,
    context_precision, context_recall, and answer_correctness for each pipeline.

    LangSmith evaluation runs as a secondary layer for tracing and LLM-as-judge scoring.

    Usage:
        python src/evaluate.py                          # Run both pipelines
        python src/evaluate.py --pipeline conventional  # Only conventional
        python src/evaluate.py --pipeline agentic       # Only agentic
        python src/evaluate.py --skip-langsmith         # Skip LangSmith, only RAGAS
        python src/evaluate.py --upload false           # Local-only LangSmith eval
    """
    parser = argparse.ArgumentParser(description="Evaluate RAG pipelines with RAGAS (primary) + LangSmith (secondary)")
    parser.add_argument(
        "--pipeline",
        type=str,
        choices=["conventional", "agentic", "both"],
        default="both",
        help="Which pipeline to run: conventional, agentic, or both (default: both)",
    )
    parser.add_argument(
        "--skip-langsmith",
        action="store_true",
        help="Skip LangSmith evaluation, only run RAGAS metrics",
    )
    parser.add_argument(
        "--max-new-questions",
        type=int,
        default=None,
        help="Limit to N new (not yet evaluated) questions per pipeline (default: all)",
    )
    parser.add_argument(
        "--upload",
        type=str,
        choices=["true", "false"],
        default="true",
        help="Upload results to LangSmith (default: true)",
    )
    args = parser.parse_args()

    upload_results = args.upload == "true"

    # Setup components
    llm, retriever, embeddings = setup_pipeline_components()
    questions = load_eval_dataset()

    print(f"Loaded {len(questions)} eval questions")

    # Load existing results for incremental evaluation
    conv_existing = load_existing_results("data/results/conventional")
    agent_existing = load_existing_results("data/results/agentic")

    if conv_existing:
        print(f"Found {len(conv_existing)} existing conventional result(s) — will skip those questions")
    if agent_existing:
        print(f"Found {len(agent_existing)} existing agentic result(s) — will skip those questions")

    # Filter out questions that already have results
    conv_done = {r["question"] for r in conv_existing}
    agent_done = {r["question"] for r in agent_existing}

    conv_new_questions = [q for q in questions if q["question"] not in conv_done] if args.pipeline in ("conventional", "both") else []
    agent_new_questions = [q for q in questions if q["question"] not in agent_done] if args.pipeline in ("agentic", "both") else []

    if args.max_new_questions:
        conv_new_questions = conv_new_questions[:args.max_new_questions]
        agent_new_questions = agent_new_questions[:args.max_new_questions]
        if conv_new_questions:
            print(f"Batch mode: running first {args.max_new_questions} new conventional question(s)")
        if agent_new_questions:
            print(f"Batch mode: running first {args.max_new_questions} new agentic question(s)")

    conv_results = None
    agent_results = None
    conv_metrics = None
    agent_metrics = None

    # --- Primary: RAGAS Evaluation ---
    if args.pipeline in ("conventional", "both"):
        if conv_new_questions:
            print(f"\n=== Running Conventional RAG ({len(conv_new_questions)} new question(s)) ===")
            conv_results = run_conventional_pipeline(conv_new_questions, retriever, llm)
            # Score only NEW results, then merge with existing per-question metrics
            print("\nComputing RAGAS metrics for new Conventional results only...")
            _, conv_per_q = compute_ragas_metrics(conv_results)
            for i, r in enumerate(conv_results):
                r.update(conv_per_q[i])
            # Combine old + new per-question metrics for overall averages
            all_per_q = []
            for r in conv_existing + conv_results:
                row = {k: r.get(k) for k in ("faithfulness", "answer_relevancy", "context_precision", "context_recall", "answer_correctness")}
                row = {k: v for k, v in row.items() if v is not None}
                all_per_q.append(row)
            conv_metrics = {}
            for metric in ("faithfulness", "answer_relevancy", "context_precision", "context_recall", "answer_correctness"):
                vals = [q[metric] for q in all_per_q if metric in q and q[metric] is not None]
                if vals:
                    conv_metrics[metric] = sum(vals) / len(vals)
            save_results(conv_results, conv_metrics, "data/results/conventional")
        elif conv_existing:
            print("\n=== Conventional RAG: All questions already evaluated ===")
            conv_metrics = load_saved_metrics("data/results/conventional", len(conv_existing))
            if conv_metrics is None:
                print("Recomputing metrics from existing results...")
                conv_metrics, _ = compute_ragas_metrics(conv_existing)
                save_results([], conv_metrics, "data/results/conventional")
            else:
                print("Using cached metrics (no recomputation needed).")
        else:
            print("\n=== Running Conventional RAG ===")
            conv_results = run_conventional_pipeline(questions, retriever, llm)
            print("\nComputing RAGAS metrics for Conventional RAG...")
            conv_metrics, conv_per_q = compute_ragas_metrics(conv_results)
            for i, r in enumerate(conv_results):
                r.update(conv_per_q[i])
            save_results(conv_results, conv_metrics, "data/results/conventional")

    if args.pipeline in ("agentic", "both"):
        if agent_new_questions:
            print(f"\n=== Running Agentic RAG ({len(agent_new_questions)} new question(s)) ===")
            agent_results = run_agentic_pipeline(agent_new_questions, retriever, llm)
            # Score only NEW results, then merge with existing per-question metrics
            print("\nComputing RAGAS metrics for new Agentic results only...")
            _, new_per_q = compute_ragas_metrics(agent_results)
            for i, r in enumerate(agent_results):
                r.update(new_per_q[i])
            # Combine old + new per-question metrics for overall averages
            all_per_q = []
            for r in agent_existing + agent_results:
                row = {k: r.get(k) for k in ("faithfulness", "answer_relevancy", "context_precision", "context_recall", "answer_correctness")}
                row = {k: v for k, v in row.items() if v is not None}
                all_per_q.append(row)
            agent_metrics = {}
            for metric in ("faithfulness", "answer_relevancy", "context_precision", "context_recall", "answer_correctness"):
                vals = [q[metric] for q in all_per_q if metric in q and q[metric] is not None]
                if vals:
                    agent_metrics[metric] = sum(vals) / len(vals)
            save_results(agent_results, agent_metrics, "data/results/agentic")
        elif agent_existing:
            print("\n=== Agentic RAG: All questions already evaluated ===")
            agent_metrics = load_saved_metrics("data/results/agentic", len(agent_existing))
            if agent_metrics is None:
                print("Recomputing metrics from existing results...")
                agent_metrics, _ = compute_ragas_metrics(agent_existing)
                save_results([], agent_metrics, "data/results/agentic")
            else:
                print("Using cached metrics (no recomputation needed).")
        else:
            print("\n=== Running Agentic RAG ===")
            agent_results = run_agentic_pipeline(questions, retriever, llm)
            print("\nComputing RAGAS metrics for Agentic RAG...")
            agent_metrics, agent_per_q = compute_ragas_metrics(agent_results)
            for i, r in enumerate(agent_results):
                r.update(agent_per_q[i])
            save_results(agent_results, agent_metrics, "data/results/agentic")

    # --- Local Comparison (RAGAS) ---
    if args.pipeline == "both" and conv_metrics and agent_metrics:
        print_comparison(conv_metrics, agent_metrics)

    # --- Secondary: LangSmith Evaluation (optional) ---
    if not args.skip_langsmith:
        dataset = create_langsmith_dataset(questions, dataset_name="npu-rag-eval")
        dataset_name = dataset.name
        evaluators = get_evaluators()

        from src.targets import make_conventional_target, make_agentic_target

        if args.pipeline in ("conventional", "both"):
            print("\n=== LangSmith: Conventional RAG ===")
            conv_target = make_conventional_target(retriever, llm)
            conv_exp_results = run_langsmith_evaluation(
                target_fn=conv_target,
                dataset_name=dataset_name,
                evaluators=evaluators,
                experiment_prefix="conventional-rag",
                max_concurrency=2,
                upload_results=upload_results,
            )
            print(f"LangSmith experiment URL: {conv_exp_results.url}")

        if args.pipeline in ("agentic", "both"):
            print("\n=== LangSmith: Agentic RAG ===")
            agentic_target = make_agentic_target(retriever, llm)
            agent_exp_results = run_langsmith_evaluation(
                target_fn=agentic_target,
                dataset_name=dataset_name,
                evaluators=evaluators,
                experiment_prefix="agentic-rag",
                max_concurrency=2,
                upload_results=upload_results,
            )
            print(f"LangSmith experiment URL: {agent_exp_results.url}")

    # Graceful shutdown: cancel pending async tasks and close event loop
    # This prevents "Fatal error on SSL transport" warnings on Windows
    # caused by LiteLLM background tasks trying to cleanup after loop closure
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            for task in asyncio.all_tasks(loop):
                task.cancel()
    except RuntimeError:
        pass  # No event loop exists yet — nothing to clean up


if __name__ == "__main__":
    main()
