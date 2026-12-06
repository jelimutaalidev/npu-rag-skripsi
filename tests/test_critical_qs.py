"""Quick test: run v2 agentic on critical questions (Q4, Q8)."""
import json
import asyncio
import sys
import io
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

CRITICAL_INDICES = [3, 7]  # Q4 (cuti akademik - multi-hop), Q8 (alih jenjang - catastrophic "Saya tidak tahu")

def load_eval_dataset(path="data/eval/eval_questions.jsonl"):
    questions = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and line.startswith("{"):
                questions.append(json.loads(line))
    return questions

def main():
    from src.evaluate import setup_pipeline_components

    llm, retriever, _ = setup_pipeline_components()
    from src.agentic_rag import build_agentic_rag

    agentic_fn = build_agentic_rag(retriever, llm)

    questions = load_eval_dataset()
    critical = [questions[i] for i in CRITICAL_INDICES]

    print(f"Running v2 Agentic on {len(critical)} critical questions...\n")

    for i, q in enumerate(critical):
        print(f"{'='*70}")
        print(f"[{i+1}/{len(critical)}] Q{CRITICAL_INDICES[i]+1}: {q['question']}")
        print(f"{'='*70}")

        result = agentic_fn(q["question"])

        print(f"\n  main_intent: {result.get('main_intent', 'N/A')}")
        sqs = result.get("sub_questions", [])
        if sqs:
            print(f"  sub_questions ({len(sqs)}):")
            for j, sq in enumerate(sqs):
                print(f"    {j+1}. {sq}")
        else:
            print(f"  sub_questions: (none — single question)")

        sas = result.get("sub_answers", [])
        if sas:
            print(f"  sub_answers:")
            for sa in sas:
                icon = "[OK]" if sa.get("found") else "[NO]"
                print(f"    {icon} {sa.get('sub_q', '?')[:80]}")

        print(f"\n  iterations: {result.get('iterations', 0)}")
        print(f"  num_steps: {result.get('num_steps', 0)}")
        print(f"\n  ANSWER: {result['answer']}")
        print(f"\n  Ground truth: {q['ground_truth']}")
        print()

        # Brief manual assessment
        agent_answer = result['answer'].lower()
        gt = q['ground_truth'].lower()
        if 'tidak tahu' in agent_answer or 'tidak menemukan' in agent_answer:
            print(f"  [WARN] Answer indicates no information found!")
        elif any(kw in agent_answer for kw in gt.split()[:3]):
            print(f"  [OK] Seems relevant to ground truth")
        else:
            print(f"  [CHECK] Answer may differ from ground truth")
        print()

if __name__ == "__main__":
    main()
