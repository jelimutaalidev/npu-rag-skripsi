"""Extract baseline & agentic answers for 3 selected kueri. READ-ONLY."""
import json, os

os.environ["LANGCHAIN_TRACING_V2"] = "false"
os.environ["LANGSMITH_TRACING"] = "false"

with open("data/results/results_FINAL.json", "r", encoding="utf-8") as f:
    data = json.load(f)

# Load ground truth
with open("data/eval/eval_questions.jsonl", "r", encoding="utf-8") as f:
    gt_lines = f.readlines()

TARGETS = [0, 5, 7]

for idx in TARGETS:
    gt = json.loads(gt_lines[idx])
    baseline_q = data["baseline"]["questions"][idx]
    agentic_q = data["agentic"]["questions"][idx]

    print(f"{'='*70}")
    print(f"IDX {idx}")
    print(f"{'='*70}")
    print(f"\nKUERI:")
    print(f"{gt['question']}")
    print(f"\nGROUND TRUTH:")
    print(f"{gt['ground_truth']}")
    print(f"\n--- BASELINE ---")
    print(f"Answer ({len(baseline_q['answer'])} chars):")
    print(baseline_q["answer"])
    print(f"\nContexts retrieved: {len(baseline_q.get('contexts', []))}")
    for ci, ctx in enumerate(baseline_q.get("contexts", [])):
        print(f"  [ctx {ci+1}] {ctx[:150]}...")

    print(f"\n--- AGENTIC ---")
    a_answer = agentic_q["answer"]
    if isinstance(a_answer, dict):
        a_answer = a_answer.get("answer", str(a_answer))
    print(f"Answer ({len(str(a_answer))} chars):")
    print(a_answer)

    a_contexts = agentic_q.get("contexts", [])
    if isinstance(a_contexts, dict):
        a_contexts = a_contexts.get("contexts", [])
    print(f"\nContexts retrieved: {len(a_contexts)}")
    for ci, ctx in enumerate(a_contexts):
        if isinstance(ctx, str):
            print(f"  [ctx {ci+1}] {ctx[:150]}...")
        else:
            print(f"  [ctx {ci+1}] {str(ctx)[:150]}...")

    # Metrics
    ragas = agentic_q["ragas"]
    print(f"\nMetrics (agentic):")
    for k, v in ragas.items():
        if isinstance(v, dict) and "mean" in v:
            print(f"  {k}: {v['mean']:.4f} (std={v['std']:.4f})")
        else:
            print(f"  {k}: {v}")

    bl_ragas = baseline_q["ragas"]
    print(f"Metrics (baseline):")
    for k, v in bl_ragas.items():
        print(f"  {k}: {v}")

    print()
