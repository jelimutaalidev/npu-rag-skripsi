"""Check current agentic v2 results and compare with conventional baseline."""
import os, json, sys
sys.stdout = __import__('io').TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# --- Load agentic v2 results ---
if not os.path.exists("data/results/agentic/results.jsonl"):
    print("No agentic results found. Run evaluate.py first.")
    sys.exit(1)

with open("data/results/agentic/results.jsonl", encoding="utf-8") as f:
    agent_results = [json.loads(l) for l in f]

with open("data/results/agentic/summary.json", encoding="utf-8") as f:
    agent_summary = json.load(f)

# --- Load conventional baseline ---
with open("data/results/conventional/results.jsonl", encoding="utf-8") as f:
    conv_results = [json.loads(l) for l in f]

with open("data/results/conventional/summary.json", encoding="utf-8") as f:
    conv_summary = json.load(f)

print(f"Agentic v2: {len(agent_results)} / 9 questions")
print(f"Conventional: {len(conv_results)} / 9 questions")

if len(agent_results) < 9:
    print(f"\n[WARN] Hanya {len(agent_results)} dari 9 soal selesai.")
    done_qs = {r["question"][:60] for r in agent_results}
    print("Sisa soal yang belum:")
    with open("data/eval/eval_questions.jsonl", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and line.startswith("{"):
                q = json.loads(line)["question"][:60]
                if q not in done_qs:
                    print(f"  - {q}...")
    sys.exit(0)

# --- Per-question comparison ---
print(f"\n{'='*70}")
print(f"{'PER QUESTION COMPARISON':^70}")
print(f"{'='*70}")
print(f"{'Q':<3} {'Faithfulness':>12} {'Ctx Precision':>14} {'Ctx Recall':>12} {'Ans Relevancy':>14} {'Ans Correctness':>16}")
print(f"{'-'*3} {'-'*12} {'-'*14} {'-'*12} {'-'*14} {'-'*16}")
print(f"{'CONV':<3}")
for i, r in enumerate(conv_results):
    f = lambda k: r.get(k) or 0
    print(f"{'':3} {f('faithfulness'):>12.4f} {f('context_precision'):>14.4f} {f('context_recall'):>12.4f} {f('answer_relevancy'):>14.4f} {f('answer_correctness'):>16.4f}")
print(f"{'AGENT V2':<3}")
for i, r in enumerate(agent_results):
    f = lambda k: r.get(k) or 0
    print(f"{'':3} {f('faithfulness'):>12.4f} {f('context_precision'):>14.4f} {f('context_recall'):>12.4f} {f('answer_relevancy'):>14.4f} {f('answer_correctness'):>16.4f}")

# --- Summary comparison ---
print(f"\n{'='*70}")
print(f"{'OVERALL SUMMARY':^70}")
print(f"{'='*70}")
print(f"{'Metric':<25} {'Conventional':>12} {'Agentic v2':>12} {'Delta':>12}")
print(f"{'-'*25} {'-'*12} {'-'*12} {'-'*12}")
conv_m = conv_summary.get("metrics", {})
agent_m = agent_summary.get("metrics", {})
for metric in ["faithfulness", "answer_relevancy", "context_precision", "context_recall", "answer_correctness"]:
    cv = conv_m.get(metric, 0)
    av = agent_m.get(metric, 0)
    delta = av - cv
    print(f"{metric:<25} {cv:>12.4f} {av:>12.4f} {delta:>+12.4f}")

# --- Highlight top improvements / regressions ---
print(f"\n{'='*70}")
print(f"{'KEY FINDINGS':^70}")
print(f"{'='*70}")
for i, (ar, cr) in enumerate(zip(agent_results, conv_results)):
    qnum = i + 1
    for metric in ["faithfulness", "context_precision", "context_recall", "answer_correctness"]:
        av = ar.get(metric) or 0
        cv = cr.get(metric) or 0
        delta = av - cv
        if abs(delta) >= 0.2:
            direction = "IMPROVED" if delta > 0 else "REGRESSED"
            print(f"Q{qnum} {direction} on {metric}: {cv:.3f} -> {av:.3f} (delta {delta:+.3f})")

# --- List all answers for critique ---
print(f"\n{'='*70}")
print(f"{'ANSWERS (v2)':^70}")
print(f"{'='*70}")
for i, r in enumerate(agent_results):
    print(f"\n--- Q{i+1} ---")
    print(f"Answer: {r['answer'][:300]}")
    with open("data/eval/eval_questions.jsonl", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and line.startswith("{"):
                qd = json.loads(line)
                if qd["question"].startswith(r["question"][:40]):
                    print(f"Ground truth: {qd['ground_truth']}")
                    break
