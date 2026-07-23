"""Verify Lampiran A content against actual data. READ-ONLY."""
import json, os

os.environ["LANGCHAIN_TRACING_V2"] = "false"
os.environ["LANGSMITH_TRACING"] = "false"

with open("data/results/results_FINAL.json", "r", encoding="utf-8") as f:
    data = json.load(f)

with open("data/eval/eval_questions.jsonl", "r", encoding="utf-8") as f:
    gt_lines = f.readlines()

TARGETS = [0, 5, 7]

for idx in TARGETS:
    gt = json.loads(gt_lines[idx])
    bl = data["baseline"]["questions"][idx]
    ag = data["agentic"]["questions"][idx]

    bl_answer = bl["answer"]
    ag_answer = ag["answer"]
    if isinstance(ag_answer, dict):
        ag_answer = ag_answer.get("answer", str(ag_answer))

    bl_ragas = bl["ragas"]
    ag_ragas = ag["ragas"]

    print(f"{'='*70}")
    print(f"IDX {idx} — VERIFICATION")
    print(f"{'='*70}")

    # 1. Question
    print(f"\n[1] QUESTION:")
    print(f"  Data: {gt['question'][:80]}...")

    # 2. Ground Truth
    print(f"\n[2] GROUND TRUTH:")
    print(f"  Data: {gt['ground_truth'][:100]}...")

    # 3. Baseline Answer
    print(f"\n[3] BASELINE ANSWER:")
    print(f"  Length: {len(bl_answer)} chars")
    print(f"  Data: {bl_answer[:200]}...")

    # 4. Agentic Answer
    print(f"\n[4] AGENTIC ANSWER:")
    print(f"  Length: {len(str(ag_answer))} chars")
    print(f"  Data: {str(ag_answer)[:200]}...")

    # 5. Metrics
    print(f"\n[5] BASELINE METRICS:")
    print(f"  Faithfulness: {bl_ragas.get('faithfulness', 'N/A')}")
    print(f"  Answer Relevancy: {bl_ragas.get('answer_relevancy', 'N/A')}")
    print(f"  Context Precision: {bl_ragas.get('context_precision', 'N/A')}")
    print(f"  Context Recall: {bl_ragas.get('context_recall', 'N/A')}")

    print(f"\n[6] AGENTIC METRICS:")
    for k, v in ag_ragas.items():
        if isinstance(v, dict) and "mean" in v:
            print(f"  {k}: {v['mean']:.4f}")
        else:
            print(f"  {k}: {v}")

    # 6. Specific verification for idx 5
    if idx == 5:
        print(f"\n[7] BASELINE ANSWER — FULL TEXT:")
        print(bl_answer)
        print(f"\n[8] AGENTIC ANSWER — FULL TEXT:")
        print(str(ag_answer))

    print()
