"""RAGAS evaluation pipeline for comparing conventional and agentic RAG."""
import os
import sys
import json
import random
import argparse
import numpy as np
from pathlib import Path
from dotenv import load_dotenv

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


def run_pipeline_on_dataset(pipeline_fn, questions: list[dict], retriever) -> list[dict]:
    """Run a pipeline on all eval questions and collect results.

    Args:
        pipeline_fn: Function that takes (query, retriever, llm) or just (query).
        questions: List of eval questions.
        retriever: ChromaDB retriever.

    Returns:
        List of result dicts with question, answer, contexts, ground_truth.
    """
    results = []
    for i, q in enumerate(questions):
        print(f"  [{i+1}/{len(questions)}] {q['question']}")
        result = pipeline_fn(q["question"])
        results.append({
            "question": q["question"],
            "answer": result["answer"],
            "contexts": result["contexts"],
            "ground_truth": q["ground_truth"],
        })
    return results


def compute_ragas_metrics(results: list[dict], llm, embeddings) -> dict:
    """Compute RAGAS metrics for a set of results.
    
    Args:
        results: List of result dicts from run_pipeline_on_dataset.
        llm: LLM instance for RAGAS evaluation (Groq via LangChain).
        embeddings: Embeddings instance for RAGAS evaluation.
    
    Returns:
        Dict of metric name -> average score.
    """
    from ragas import evaluate
    from ragas.metrics import Faithfulness, AnswerRelevancy, ContextPrecision, ContextRecall, AnswerCorrectness
    from ragas.llms import LangchainLLMWrapper
    from ragas.embeddings import LangchainEmbeddingsWrapper
    from datasets import Dataset
    
    dataset = Dataset.from_list(results)
    ragas_llm = LangchainLLMWrapper(llm)
    ragas_embeddings = LangchainEmbeddingsWrapper(embeddings)
    
    ragas_result = evaluate(
        dataset,
        metrics=[
            Faithfulness(llm=ragas_llm),
            AnswerRelevancy(llm=ragas_llm, embeddings=ragas_embeddings),
            ContextPrecision(llm=ragas_llm),
            ContextRecall(llm=ragas_llm),
            AnswerCorrectness(llm=ragas_llm, embeddings=ragas_embeddings),
        ],
        raise_exceptions=False,
    )
    
    # Extract average scores from the results
    # ragas_result.scores is List[Dict[str, Any]] - one dict per row
    avg_scores = {}
    for score_dict in ragas_result.scores:
        for metric_name, score_value in score_dict.items():
            if metric_name not in avg_scores:
                avg_scores[metric_name] = []
            if isinstance(score_value, (int, float)):
                avg_scores[metric_name].append(score_value)
    
    return {name: sum(vals) / len(vals) for name, vals in avg_scores.items() if vals}


def save_results(results: list[dict], metrics: dict, path: str):
    """Save results and metrics to JSONL and summary JSON.

    Args:
        results: Per-question results.
        metrics: Aggregated RAGAS metrics.
        path: Output directory.
    """
    os.makedirs(path, exist_ok=True)

    results_path = os.path.join(path, "results.jsonl")
    with open(results_path, "w", encoding="utf-8") as f:
        for r in results:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    summary_path = os.path.join(path, "summary.json")
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump({"metrics": metrics, "num_questions": len(results)}, f, indent=2)

    print(f"Results saved to {results_path}")
    print(f"Summary saved to {summary_path}")


def run_conventional(questions, retriever, llm, embeddings):
    """Run conventional RAG pipeline and compute RAGAS metrics."""
    from src.conventional_rag import conventional_rag

    print("\n=== Running Conventional RAG ===")
    conv_results = []
    for i, q in enumerate(questions):
        print(f"  [{i+1}/{len(questions)}] {q['question']}")
        result = conventional_rag(q["question"], retriever, llm)
        conv_results.append({
            "question": q["question"],
            "answer": result["answer"],
            "contexts": result["contexts"],
            "ground_truth": q["ground_truth"],
        })

    print("\nComputing RAGAS metrics for Conventional RAG...")
    conv_metrics = compute_ragas_metrics(conv_results, llm, embeddings)
    save_results(conv_results, conv_metrics, "data/results/conventional")
    return conv_results, conv_metrics


def run_agentic(questions, retriever, llm, embeddings):
    """Run agentic RAG pipeline and compute RAGAS metrics."""
    from src.agentic_rag import build_agentic_rag
    
    print("\n=== Running Agentic RAG ===")
    agentic_fn = build_agentic_rag(retriever, llm)
    agent_results = []
    for i, q in enumerate(questions):
        print(f"  [{i+1}/{len(questions)}] {q['question']}")
        result = agentic_fn(q["question"])
        agent_results.append({
            "question": q["question"],
            "answer": result["answer"],
            "contexts": result["contexts"],
            "ground_truth": q["ground_truth"],
        })

    print("\nComputing RAGAS metrics for Agentic RAG...")
    agent_metrics = compute_ragas_metrics(agent_results, llm, embeddings)
    save_results(agent_results, agent_metrics, "data/results/agentic")
    return agent_results, agent_metrics


def print_comparison(conv_metrics, agent_metrics):
    """Print comparison table."""
    print("\n=== COMPARISON ===")
    print(f"{'Metric':<25} {'Conventional':>12} {'Agentic':>12}")
    print("-" * 50)
    for metric in conv_metrics:
        print(f"{metric:<25} {conv_metrics[metric]:>12.4f} {agent_metrics[metric]:>12.4f}")


def main():
    """Run evaluation: conventional, agentic, or both pipelines -> RAGAS metrics -> save results."""
    parser = argparse.ArgumentParser(description="Evaluate RAG pipelines with RAGAS metrics")
    parser.add_argument(
        "--pipeline",
        type=str,
        choices=["conventional", "agentic", "both"],
        default="both",
        help="Which pipeline to run: conventional, agentic, or both (default: both)",
    )
    args = parser.parse_args()

    from src.ingest import load_chroma, get_embeddings
    from langchain_groq import ChatGroq

    # Use 8B model to avoid Groq rate limits during evaluation
    llm = ChatGroq(model="llama-3.1-8b-instant", temperature=0)
    embeddings = get_embeddings()
    vector_store = load_chroma()
    retriever = vector_store.as_retriever(search_kwargs={"k": 3})
    questions = load_eval_dataset()

    print(f"Loaded {len(questions)} eval questions")
    print(f"ChromaDB collection has {vector_store._collection.count()} documents")
    print(f"Pipeline: {args.pipeline}")

    conv_metrics = None
    agent_metrics = None

    if args.pipeline in ("conventional", "both"):
        _, conv_metrics = run_conventional(questions, retriever, llm, embeddings)

    if args.pipeline in ("agentic", "both"):
        _, agent_metrics = run_agentic(questions, retriever, llm, embeddings)

    if args.pipeline == "both" and conv_metrics and agent_metrics:
        print_comparison(conv_metrics, agent_metrics)


if __name__ == "__main__":
    main()
