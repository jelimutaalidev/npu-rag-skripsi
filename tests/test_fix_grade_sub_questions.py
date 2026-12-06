"""Phase 5: Verify fix for grade_sub_questions — run idx 6 & 7 with FIXED code.
Verifikasi: sub_answers sekarang persist, routing pakai all_found."""
import os
import sys
import json

_project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

sys.stdout.reconfigure(encoding='utf-8') if hasattr(sys.stdout, 'reconfigure') else None

from dotenv import load_dotenv
load_dotenv()

from src.agentic_rag import build_agentic_rag
from src.ingest import load_chroma
from langchain_groq import ChatGroq
from langchain_core.rate_limiters import InMemoryRateLimiter

EVAL_FILE = "data/eval/eval_questions.jsonl"
RESULTS_FILE = "data/results/results_agentic_v2_test_idx6_7.jsonl"


def print_sep(title):
    print(f"\n{'='*70}")
    print(f"  {title}")
    print(f"{'='*70}")


def load_eval_questions(filepath):
    questions = []
    with open(filepath, 'r', encoding='utf-8') as f:
        for i, line in enumerate(f):
            q = json.loads(line.strip())
            questions.append(q)
    return questions


def main():
    all_qs = load_eval_questions(EVAL_FILE)
    target_indices = [6, 7]
    targets = [(i, all_qs[i]) for i in target_indices]

    print_sep("PHASE 5: VERIFY FIX — grade_sub_questions (v3)")
    for i, q in targets:
        print(f"  [{i}] {q['question'][:80]}...")

    print("\n  Loading retriever and LLM...")
    vs = load_chroma()
    retriever = vs.as_retriever(search_kwargs={"k": 3})

    rpm_limiter = InMemoryRateLimiter(
        requests_per_second=30 / 60,
        check_every_n_seconds=0.1,
        max_bucket_size=30,
    )
    llm = ChatGroq(model="openai/gpt-oss-120b", temperature=0, rate_limiter=rpm_limiter)

    agent_fn = build_agentic_rag(retriever, llm)
    print("  Agent built successfully.\n")

    results = []
    for idx, q_data in targets:
        question = q_data["question"]
        ground_truth = q_data["ground_truth"]

        print_sep(f"RUNNING IDX {idx}")
        print(f"  Q: {question[:100]}...")
        print(f"  GT: {ground_truth[:100]}...")

        result = agent_fn(question)

        iterations = result.get("iterations", -1)
        sub_answers = result.get("sub_answers", [])
        sub_questions = result.get("sub_questions", [])
        answer = result.get("answer", "")

        print(f"\n  === RESULTS ===")
        print(f"  Iterations: {iterations}")
        print(f"  Sub-questions ({len(sub_questions)}):")
        for sq in sub_questions:
            print(f"    - {sq[:80]}...")
        print(f"  Sub-answers ({len(sub_answers)}):")
        for sa in sub_answers:
            print(f"    - found={sa.get('found')} | {sa.get('sub_q', '')[:60]}...")

        # Verify fix
        if sub_answers:
            found = sum(1 for s in sub_answers if s.get("found"))
            total = len(sub_answers)
            print(f"\n  >>> {found}/{total} sub-questions answered")
            if sub_questions:
                if found == total:
                    print(f"  >>> STATUS: ALL answered → synthesize before loop exhaust")
                elif iterations < 5:
                    print(f"  >>> STATUS: {found}/{total} answered, {iterations} iter still continuing search")
                else:
                    print(f"  >>> STATUS: {found}/{total} answered but loop exhausted (5 iter)")
        else:
            print(f"  >>> No sub-questions (single question)")
            print(f"  >>> STATUS: {'Synthesized' if 'Tidak ditemukan' not in answer[:50] else 'No answer found'}")

        print(f"\n  Answer preview:\n  {answer[:500]}\n")

        results.append({
            "idx": idx,
            "question": question,
            "ground_truth": ground_truth,
            "answer": answer,
            "iterations": iterations,
            "sub_questions": sub_questions,
            "sub_answers": sub_answers,
        })

    # Save to separate file (DO NOT overwrite original results_agentic.jsonl)
    os.makedirs(os.path.dirname(RESULTS_FILE), exist_ok=True)
    with open(RESULTS_FILE, 'w', encoding='utf-8') as f:
        for r in results:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    print(f"\n  Results saved: {RESULTS_FILE}")

    print_sep("PHASE 5 SUMMARY")
    for r in results:
        sa = r.get("sub_answers", [])
        sq = r.get("sub_questions", [])
        if sq:
            found = sum(1 for s in sa if s.get("found")) if sa else 0
            print(f"  [idx {r['idx']}] iter={r['iterations']} | sub_q={len(sq)} | sub_a={found}/{len(sq) if sa else 0}")
        else:
            print(f"  [idx {r['idx']}] iter={r['iterations']} | single question")


if __name__ == "__main__":
    main()
