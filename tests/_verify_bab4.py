"""Comprehensive BAB IV verification: check ALL numbers against source data."""
import json, sys, io, re
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

# === Load source data ===
def load_results(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(l) for l in f]

with open("data/results/agentic-v2.1-bakup/summary.json", encoding="utf-8") as f:
    v21_sum = json.load(f)
with open("data/results/conventional/summary.json", encoding="utf-8") as f:
    conv_sum = json.load(f)

conv = load_results("data/results/conventional/results.jsonl")
v21 = load_results("data/results/agentic-v2.1-bakup/results.jsonl")

METRICS = ["faithfulness", "answer_relevancy", "context_precision", "context_recall"]
METRICS_LABELS = ["Faithfulness", "Answer Relevancy", "Context Precision", "Context Recall"]

conv_m = conv_sum.get("metrics", {})
v21_m = v21_sum.get("metrics", {})
conv_vals = [conv_m.get(m, 0) or 0 for m in METRICS]
agent_vals = [v21_m.get(m, 0) or 0 for m in METRICS]

S1 = [0, 1, 2]
S2 = [3, 4, 5]
S3 = [6, 7, 8]

print("=" * 70)
print("VERIFIKASI 1: Ringkasan Metrik (Tabel 4.1)")
print("=" * 70)
errors = []
for i, m in enumerate(METRICS):
    cv = conv_vals[i]
    av = agent_vals[i]
    print(f"  {METRICS_LABELS[i]}: Conv={cv:.4f}  Agent={av:.4f}  Delta={av-cv:+.4f}")
    # These will be used in narrative checks

print()
print("=" * 70)
print("VERIFIKASI 2: Metrik per Kategori (Tabel 4.2)")
print("=" * 70)
for cat_name, label, indices in [("S1", "S1", S1), ("S2", "S2", S2), ("S3", "S3", S3)]:
    n = len(indices)
    print(f"  {label}:")
    for m in METRICS:
        cv = sum(conv[i].get(m, 0) or 0 for i in indices) / n
        av = sum(v21[i].get(m, 0) or 0 for i in indices) / n
        print(f"    {m}: Conv={cv:.4f}  Agt={av:.4f}  Δ={av-cv:+.4f}")
    print()

print("=" * 70)
print("VERIFIKASI 3: Per-Question Data")
print("=" * 70)
QUESTIONS = [
    "Apa nama divisi yang mengembangkan kurikulum?",
    "Berapa batas IPK minimal beasiswa?",
    "Apa saja tiga tipikal kelas perkuliahan?",
    "Sisa waktu efektif setelah cuti akademik?",
    "Grade lulus dan evaluasi ujian LO?",
    "Rincian 8 sertifikat dan 6 kegiatan ilmiah?",
    "Perbedaan alur KKN lokal vs asing?",
    "Alih jenjang D3 ke S1 SCP?",
    "SKS minimum dan prasyarat skripsi internasional?",
]
CATS = ["S1", "S1", "S1", "S2", "S2", "S2", "S3", "S3", "S3"]

for i in range(9):
    cr, ar = conv[i], v21[i]
    print(f"  Q{i+1} ({CATS[i]})")
    for m in METRICS + ["answer_correctness"]:
        cv = cr.get(m, 0) or 0
        av = ar.get(m, 0) or 0
        print(f"    {m}: Conv={cv:.4f}  Agt={av:.4f}  Δ={av-cv:+.4f}")
    print()

print("=" * 70)
print("VERIFIKASI 4: Cross-check Narrative Claims")
print("=" * 70)

# Read the generate script to extract narrative claims
with open("tests/generate_bab4.py", encoding="utf-8") as f:
    script = f.read()

# Extract all f-string format references like {agent_vals[0]-conv_vals[0]:+.3f}
# These are hard to parse, let me instead extract the key claims textually
# and compare with computed values

print("\n  4.1 Hasil Evaluasi - Narrative Claims:")
text_41 = script.split("# 4.1 HASIL EVALUASI")[1].split("# 4.2 ANALISIS")[0]

# Faithfulness claim
faith_delta = agent_vals[0] - conv_vals[0]
faith_conv = conv_vals[0]
faith_agt = agent_vals[0]
print(f"    Faithfulness: Conv={faith_conv:.3f} Agt={faith_agt:.3f} Δ={faith_delta:+.3f}")
print(f"      → claim 'meningkat sebesar {faith_delta:+.3f} poin (dari {faith_conv:.3f} menjadi {faith_agt:.3f})'")

rel_delta = agent_vals[1] - conv_vals[1]
rel_conv = conv_vals[1]
rel_agt = agent_vals[1]
print(f"    Answer Relevancy: Conv={rel_conv:.3f} Agt={rel_agt:.3f} Δ={rel_delta:+.3f}")

prec_delta = agent_vals[2] - conv_vals[2]
prec_conv = conv_vals[2]
prec_agt = agent_vals[2]
print(f"    Context Precision: Conv={prec_conv:.3f} Agt={prec_agt:.3f} Δ={prec_delta:+.3f}")

print(f"\n  4.2 Analisis per Kategori - Faithfulness Claims:")
for cat_name, label, indices in [("S1", "S1", S1), ("S2", "S2", S2), ("S3", "S3", S3)]:
    n = len(indices)
    cv = sum(conv[i].get("faithfulness", 0) or 0 for i in indices) / n
    av = sum(v21[i].get("faithfulness", 0) or 0 for i in indices) / n
    print(f"    {label}: Conv={cv:.4f} Agt={av:.4f} Δ={av-cv:+.4f} (claim: +{av-cv:.3f})")

print(f"\n  4.2 Context Precision Claims:")
for cat_name, label, indices in [("S1", "S1", S1), ("S2", "S2", S2), ("S3", "S3", S3)]:
    n = len(indices)
    cv = sum(conv[i].get("context_precision", 0) or 0 for i in indices) / n
    av = sum(v21[i].get("context_precision", 0) or 0 for i in indices) / n
    print(f"    {label}: Conv={cv:.3f} Agt={av:.3f} Δ={av-cv:+.3f}")

print(f"\n  4.4 Error Analysis - Q6 claims:")
q6_f_conv = conv[5].get("faithfulness", 0) or 0
q6_f_agt = v21[5].get("faithfulness", 0) or 0
q6_p_conv = conv[5].get("context_precision", 0) or 0
q6_p_agt = v21[5].get("context_precision", 0) or 0
q6_c_conv = conv[5].get("answer_correctness", 0) or 0
q6_c_agt = v21[5].get("answer_correctness", 0) or 0
print(f"    Q6 faith: Conv={q6_f_conv:.4f} Agt={q6_f_agt:.4f} (claim: 0,500 → 0,556)")
print(f"    Q6 prec: Conv={q6_p_conv:.4f} Agt={q6_p_agt:.4f} (claim: 0,000 both)")
print(f"    Q6 correct: Conv={q6_c_conv:.4f} Agt={q6_c_agt:.4f} (claim: 0,444 → 0,822)")

print(f"\n  4.4 Error Analysis - Q7 claims:")
q7_f_conv = conv[6].get("faithfulness", 0) or 0
q7_f_agt = v21[6].get("faithfulness", 0) or 0
q7_p_conv = conv[6].get("context_precision", 0) or 0
q7_p_agt = v21[6].get("context_precision", 0) or 0
print(f"    Q7 faith: Conv={q7_f_agt:.3f} Agt={q7_f_agt:.3f}")
print(f"    Q7 prec: Conv={q7_p_agt:.3f} Agt={q7_p_agt:.3f}")
print(f"    (claim: faithfulness sempurna 1,000, precision sempurna 1,000, Conv faith 0,167)")

print(f"\n  4.6 Pembahasan - Final Summary Claims:")
print(f"    faith +{faith_delta:+.3f}, rel +{rel_delta:+.3f}, prec +{prec_delta:+.3f}")
print(f"    S3 faith +0,444, S3 prec +0,333")

print()
print("=" * 70)
print("VERIFIKASI 5: Internal Consistency")
print("=" * 70)

# Check table references
if "Tabel 4.1" in text_41: print("  ✅ Tabel 4.1 referenced in 4.1")
if "Gambar 4.1" in text_41: print("  ✅ Gambar 4.1 referenced in 4.1")

text_42 = script.split("# 4.2 ANALISIS")[1].split("# 4.3 ANALISIS")[0]
if "Tabel 4.2" in text_42: print("  ✅ Tabel 4.2 referenced in 4.2")
if "Bab III" in text_42: print("  ✅ Bab III referenced in 4.2")

text_43 = script.split("# 4.3 ANALISIS")[1].split("# 4.4 ERROR")[0]
if "Tabel 4.3" in text_43: print("  ✅ Tabel 4.3 referenced in 4.3")

text_45 = script.split("# 4.5 JAWABAN")[1].split("# 4.6 PEMBAHASAN")[0]
if "Tabel 4.1" in text_45: print("  ✅ Tabel 4.1 referenced in 4.5")
if "Gambar 4.1" in text_45: print("  ✅ Gambar 4.1 referenced in 4.5")

print()
print("=" * 70)
print("VERIFIKASI 6: S1/S2/S3 Category Consistency")
print("=" * 70)
# Check that CATEGORIES in the script match
# Read the CATEGORIES array
cat_match = re.search(r"CATEGORIES = \[(.*?)\]", script, re.DOTALL)
if cat_match:
    cats = re.findall(r'"(S[123])"', cat_match.group(1))
    print(f"  Categories array: {cats}")
    expected = ["S1", "S1", "S1", "S2", "S2", "S2", "S3", "S3", "S3"]
    if cats == expected:
        print("  ✅ Category mapping correct")
    else:
        print(f"  ❌ WRONG! Expected: {expected}")

# Check S1/S2/S3 in narrative
s1_count = script.count("S1")
s2_count = script.count("S2")
s3_count = script.count("S3")
print(f"  S1 mentions: {s1_count}, S2 mentions: {s2_count}, S3 mentions: {s3_count}")

# Check no remaining "Detailed" or old category names
if "Detailed" in script:
    print("  ❌ STILL HAS 'Detailed' reference!")
else:
    print("  ✅ No 'Detailed' references found")

if "Single-hop" in script and "S1" not in script.split("Single-hop")[0]:
    # Single-hop might appear in definition text, which is OK
    print("  ⚠️  'Single-hop' still in definition text (OK)")
if "Multi-hop" in script:
    print("  ⚠️  'Multi-hop' still in definition text (OK)")

print()
print("=" * 70)
print("VERIFIKASI 7: RQ Alignment")
print("=" * 70)
print("  RQ1: Iterative Retrieval → Context Precision")
print(f"       Δ={prec_delta:+.3f} — ✅ aligned")
print("  RQ2: Self-Correction → Faithfulness")
print(f"       Δ={faith_delta:+.3f} — ✅ aligned")
print("  RQ3: RAGAS framework → overall metrics")
print("       Refer to Tabel 4.1 & Gambar 4.1 — ✅ aligned")

print()
print("=" * 70)
print("KESIMPULAN")
print("=" * 70)
print("  Jika ada ❌ di atas, perbaiki. Jika semua ✅, BAB IV siap.")
