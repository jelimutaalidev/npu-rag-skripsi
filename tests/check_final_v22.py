"""Check final v2.2 results and compare with v2.1 and conventional."""
import sys, json, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# --- Load v2.2 agentic ---
with open("data/results/agentic/results.jsonl", encoding="utf-8") as f:
    v22 = [json.loads(l) for l in f]

with open("data/results/agentic/summary.json", encoding="utf-8") as f:
    v22_sum = json.load(f)

print(f"v2.2: {len(v22)} / 9 questions")
if len(v22) < 9:
    print(f"[WARN] Hanya {len(v22)} soal. Cari yang kurang...")
    done = {r["question"][:60] for r in v22}
    with open("data/eval/eval_questions.jsonl", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and line.startswith("{"):
                q = json.loads(line)["question"][:60]
                if q not in done:
                    print(f"  Kurang: {q}")
    # Still print what we have
else:
    print("9/9 Complete!")

# --- Load v2.1 ---
with open("data/results/agentic-v2.1-bakup/results.jsonl", encoding="utf-8") as f:
    v21 = [json.loads(l) for l in f]
with open("data/results/agentic-v2.1-bakup/summary.json", encoding="utf-8") as f:
    v21_sum = json.load(f)

# --- Load conventional ---
with open("data/results/conventional/results.jsonl", encoding="utf-8") as f:
    conv = [json.loads(l) for l in f]
with open("data/results/conventional/summary.json", encoding="utf-8") as f:
    conv_sum = json.load(f)

# --- Overall comparison ---
print(f"\n{'='*70}")
print(f"{'OVERALL COMPARISON':^70}")
print(f"{'='*70}")
print(f"{'Metric':<25} {'Conv':>10} {'v2.1':>10} {'v2.2':>10} {'v2.2 vs Conv':>14}")
print(f"{'-'*25} {'-'*10} {'-'*10} {'-'*10} {'-'*14}")

conv_m = conv_sum.get("metrics", {})
v21_m = v21_sum.get("metrics", {})
v22_m = v22_sum.get("metrics", {})

for metric in ["faithfulness", "answer_relevancy", "context_precision", "context_recall", "answer_correctness"]:
    cv = conv_m.get(metric, 0) or 0
    v1v = v21_m.get(metric, 0) or 0
    v2v = v22_m.get(metric, 0) or 0
    delta = v2v - cv
    marker = "✅" if delta > 0.05 else ("⚠️" if delta > -0.05 else "🚩")
    print(f"{metric:<25} {cv:>10.4f} {v1v:>10.4f} {v2v:>10.4f} {delta:>+13.4f} {marker}")

# --- Per-question ---
print(f"\n{'='*70}")
print(f"{'PER QUESTION — v2.2 vs CONVENTIONAL':^70}")
print(f"{'='*70}")
print(f"{'Q':<3} {'metric':<20} {'Conv':>8} {'v2.2':>8} {'Delta':>8} {'Detail':<20}")
print(f"{'-'*3} {'-'*20} {'-'*8} {'-'*8} {'-'*8} {'-'*20}")

for i in range(min(len(v22), len(conv))):
    qnum = i + 1
    for metric in ["faithfulness", "context_precision", "answer_correctness"]:
        cv = conv[i].get(metric, 0) or 0
        av = v22[i].get(metric, 0) or 0
        delta = av - cv
        marker = ""
        if abs(delta) >= 0.2:
            marker = "👍" if delta > 0 else "👎"
        print(f"Q{qnum:<2} {metric:<20} {cv:>8.4f} {av:>8.4f} {delta:>+8.4f} {marker}")

# --- Answer samples ---
print(f"\n{'='*70}")
print(f"{'ANSWERS v2.2':^70}")
print(f"{'='*70}")
for i, r in enumerate(v22):
    qnum = i + 1
    ans = r["answer"][:200].replace("\n"," ").replace("\r","")
    has_table = "|---" in r["answer"]
    print(f"Q{qnum}: {'[TABLE]' if has_table else '[OK]'} {ans}")
