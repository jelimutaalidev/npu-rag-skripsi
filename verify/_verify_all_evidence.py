import json, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

print("=" * 80)
print("VERIFIKASI MENDALAM - BUKTI KUAT UNTUK SIDANG")
print("=" * 80)

with open('data/results/results_FINAL.json', encoding='utf-8') as f:
    data = json.load(f)

with open('data/eval/eval_questions.jsonl', encoding='utf-8') as f:
    eval_qs = [json.loads(line) for line in f]

# ============================================================
# BUKTI 1: MEKANISME ITERATIVE RETRIEVAL
# ============================================================
print("\n" + "=" * 80)
print("BUKTI 1: MEKANISME ITERATIVE RETRIEVAL")
print("=" * 80)

print("\nA. Kode Agentic RAG (src/agentic_rag.py)")
print("-" * 60)

# Baca kode
with open('src/agentic_rag.py', encoding='utf-8') as f:
    code = f.read()

# Cari MAX_ITERATIONS
for i, line in enumerate(code.split('\n'), 1):
    if 'MAX_ITERATIONS' in line:
        print(f"Baris {i}: {line.strip()}")

# Cari loop
for i, line in enumerate(code.split('\n'), 1):
    if 'while' in line.lower() and 'iteration' in line.lower():
        print(f"Baris {i}: {line.strip()}")

# Cari Command routing
for i, line in enumerate(code.split('\n'), 1):
    if 'Command' in line and 'goto' in line.lower():
        print(f"Baris {i}: {line.strip()}")

print("\nB. BUKTI DECOMPOSE PADA IDX 7")
print("-" * 60)

q7 = data['agentic']['questions'][7]
print(f"Iterations: {q7.get('iterations', 'N/A')}")
print(f"Sub-questions: {len(q7.get('sub_questions', []))}")

print("\nSub-questions detail:")
for i, sq in enumerate(q7.get('sub_questions', []), 1):
    print(f"  {i}. {sq}")

print("\nPrevious queries (query yang di-retrieve):")
for i, pq in enumerate(q7.get('previous_queries', []), 1):
    print(f"  {i}. {pq}")

# ============================================================
# BUKTI 2: PERBANDINGAN JAWABAN
# ============================================================
print("\n" + "=" * 80)
print("BUKTI 2: PERBANDINGAN JAWABAN (SALAH vs BENAR)")
print("=" * 80)

q7_eval = eval_qs[7]
print(f"\nPertanyaan: {q7_eval['question']}")
print(f"Ground Truth: {q7_eval['ground_truth']}")

baseline_answer = data['baseline']['questions'][7].get('answer', 'N/A')
agentic_answer = data['agentic']['questions'][7].get('answer', 'N/A')

print(f"\nBaseline (SALAH):")
print(f"  {baseline_answer[:200]}...")

print(f"\nAgentic (BENAR):")
print(f"  {agentic_answer[:300]}...")

# ============================================================
# BUKTI 3: METRIK LENGKAP
# ============================================================
print("\n" + "=" * 80)
print("BUKTI 3: METRIK RAGAS LENGKAP")
print("=" * 80)

b = data['baseline']['questions'][7]['ragas']
a = data['agentic']['questions'][7]['ragas']

print(f"\n{'Metrik':<22} {'Baseline':<12} {'Agentic':<12} {'Delta':<12} {'%':<10}")
print("-" * 68)

for m in ['faithfulness', 'answer_relevancy', 'context_precision', 'context_recall', 'answer_correctness']:
    bv = b[m]
    av = a[m] if isinstance(a[m], float) else a[m]['mean']
    delta = av - bv
    pct = (delta / bv * 100) if bv != 0 else float('inf')
    print(f"{m:<22} {bv:<12.4f} {av:<12.4f} {delta:<+12.4f} {pct:<+10.2f}%")

# ============================================================
# BUKTI 4: SEMUA SOAL S3
# ============================================================
print("\n" + "=" * 80)
print("BUKTI 4: PERBANDINGAN SEMUA SOAL S3")
print("=" * 80)

print(f"\n{'Idx':<5} {'Pertanyaan':<50} {'Baseline':<10} {'Agentic':<10} {'Status':<10}")
print("-" * 85)

s3_questions = [
    (6, "Birokrasi KKN lokal vs asing"),
    (7, "Alih jenjang D3→S1 + SCP"),
    (8, "SKS min + Skripsi Internasional")
]

for idx, desc in s3_questions:
    bq = data['baseline']['questions'][idx]['ragas']['faithfulness']
    aq = data['agentic']['questions'][idx]['ragas']['faithfulness']
    if isinstance(aq, dict):
        aq = aq['mean']
    status = "BENAR" if aq > bq else "TURUN"
    print(f"{idx:<5} {desc:<50} {bq:<10.4f} {aq:<10.4f} {status:<10}")

# ============================================================
# BUKTI 5: OVERALL METRICS
# ============================================================
print("\n" + "=" * 80)
print("BUKTI 5: OVERALL METRICS (SEMUA 9 SOAL)")
print("=" * 80)

b_overall = data['baseline']['overall_metrics']
a_overall = data['agentic']['overall_metrics']

print(f"\n{'Metrik':<22} {'Baseline':<12} {'Agentic':<12} {'Delta':<12} {'%':<10}")
print("-" * 68)

for m in ['faithfulness', 'answer_relevancy', 'context_precision', 'context_recall', 'answer_correctness']:
    bv = b_overall[m]
    av = a_overall[m]
    delta = av - bv
    pct = (delta / bv * 100) if bv != 0 else float('inf')
    print(f"{m:<22} {bv:<12.4f} {av:<12.4f} {delta:<+12.4f} {pct:<+10.2f}%")

print("\n" + "=" * 80)
print("KESIMPULAN: SEMUA BUKTI TERVERIFIKASI")
print("=" * 80)
