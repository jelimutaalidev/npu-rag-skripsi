"""Verify all claims in Tabel 4.4 against actual data. READ-ONLY."""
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

    print(f"{'='*70}")
    print(f"IDX {idx} - VERIFICATION")
    print(f"{'='*70}")

    # 1. Verify question matches
    print(f"\n[1] QUESTION:")
    print(f"  GT file: {gt['question'][:80]}...")
    print(f"  Baseline file: {bl['question'][:80]}...")
    print(f"  Agentic file: {ag['question'][:80]}...")
    print(f"  Match: {gt['question'] == bl['question'] == ag['question']}")

    # 2. Verify ground truth
    print(f"\n[2] GROUND TRUTH:")
    print(f"  {gt['ground_truth']}")

    # 3. Baseline answer
    bl_answer = bl["answer"]
    print(f"\n[3] BASELINE ANSWER ({len(bl_answer)} chars):")
    print(f"  {bl_answer[:300]}...")

    # 4. Agentic answer
    ag_answer = ag["answer"]
    if isinstance(ag_answer, dict):
        ag_answer = ag_answer.get("answer", str(ag_answer))
    print(f"\n[4] AGENTIC ANSWER ({len(str(ag_answer))} chars):")
    print(f"  {str(ag_answer)[:300]}...")

    # 5. Metrics
    print(f"\n[5] BASELINE METRICS:")
    for k, v in bl["ragas"].items():
        print(f"  {k}: {v}")

    print(f"\n[6] AGENTIC METRICS:")
    for k, v in ag["ragas"].items():
        if isinstance(v, dict) and "mean" in v:
            print(f"  {k}: mean={v['mean']:.4f}, std={v['std']:.4f}")
        else:
            print(f"  {k}: {v}")

    # 7. Contexts count
    bl_ctxs = bl.get("contexts", [])
    ag_ctxs = ag.get("contexts", [])
    if isinstance(ag_ctxs, dict):
        ag_ctxs = ag_ctxs.get("contexts", [])
    print(f"\n[7] CONTEXTS: baseline={len(bl_ctxs)}, agentic={len(ag_ctxs)}")

    # 8. Iterations
    iters = ag.get("iterations", "N/A")
    print(f"[8] ITERATIONS (agentic): {iters}")

    # 9. Verify specific claims
    print(f"\n[9] CLAIM VERIFICATION:")
    if idx == 0:
        print(f"  Claim: 'both correct' - baseline has 'Curriculum Development Unit': {'Curriculum Development Unit' in bl_answer}")
        print(f"  Claim: 'agentic more complete' - agentic mentions 'five years': {'five' in ag_answer.lower() or 'lima tahun' in ag_answer.lower()}")
    elif idx == 5:
        bl_has_8_certif = "8 sertifikat" in bl_answer.lower() or "delapan sertifikat" in bl_answer.lower()
        bl_has_6_kegiatan = "6 kegiatan" in bl_answer.lower() or "enam kegiatan" in bl_answer.lower() or "6 partisipasi" in bl_answer.lower()
        ag_has_8_certif = "8 sertifikat" in ag_answer.lower() or "delapan sertifikat" in ag_answer.lower()
        ag_has_6_kegiatan = "6 kegiatan" in ag_answer.lower() or "enam kegiatan" in ag_answer.lower() or "6 partisipasi" in ag_answer.lower()
        print(f"  Baseline has 8 sertifikat: {bl_has_8_certif}")
        print(f"  Baseline has 6 kegiatan: {bl_has_6_kegiatan}")
        print(f"  Agentic has 8 sertifikat: {ag_has_8_certif}")
        print(f"  Agentic has 6 kegiatan: {ag_has_6_kegiatan}")
        # Check if baseline explicitly says "not found"
        bl_not_found = "tidak menemukan" in bl_answer.lower() or "tidak tercantum" in bl_answer.lower()
        print(f"  Baseline says 'not found': {bl_not_found}")
    elif idx == 7:
        bl_has_1_year = "1 tahun" in bl_answer or "satu tahun" in bl_answer.lower()
        bl_has_2_year = "2 tahun" in bl_answer or "dua tahun" in bl_answer.lower()
        ag_has_2_year = "2 tahun" in ag_answer or "dua tahun" in ag_answer.lower() or "4 semester" in ag_answer
        print(f"  Baseline says '1 tahun': {bl_has_1_year}")
        print(f"  Baseline says '2 tahun': {bl_has_2_year}")
        print(f"  Agentic says '2 tahun' or '4 semester': {ag_has_2_year}")

    print()
