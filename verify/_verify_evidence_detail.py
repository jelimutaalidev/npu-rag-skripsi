import json, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

with open('data/results/results_FINAL.json', encoding='utf-8') as f:
    data = json.load(f)

with open('data/eval/eval_questions.jsonl', encoding='utf-8') as f:
    eval_qs = [json.loads(line) for line in f]

print("=" * 90)
print("BUKTI KUAT: ITERATIVE RETRIEVAL PADA BEBERAPA QUERY")
print("=" * 90)

# Detail untuk setiap query yang punya bukti
queries_with_evidence = [3, 4, 5, 7, 8]

for idx in queries_with_evidence:
    q = data['agentic']['questions'][idx]
    q_eval = eval_qs[idx]
    
    print(f"\n{'='*90}")
    print(f"IDX {idx} - {q_eval['category']}")
    print(f"{'='*90}")
    
    print(f"\nPertanyaan:")
    print(f"  {q_eval['question']}")
    
    print(f"\nGround Truth:")
    print(f"  {q_eval['ground_truth'][:150]}...")
    
    print(f"\nMekanisme Iterative:")
    print(f"  Iterations: {q.get('iterations', 0)}")
    print(f"  Sub-questions: {len(q.get('sub_questions', []))}")
    print(f"  Previous queries: {len(q.get('previous_queries', []))}")
    
    if q.get('sub_questions'):
        print(f"\n  Sub-questions detail:")
        for i, sq in enumerate(q['sub_questions'], 1):
            print(f"    {i}. {sq}")
    
    if q.get('previous_queries'):
        print(f"\n  Previous queries detail:")
        for i, pq in enumerate(q['previous_queries'], 1):
            print(f"    {i}. {pq}")
    
    # Metrik
    b = data['baseline']['questions'][idx]['ragas']['faithfulness']
    a = data['agentic']['questions'][idx]['ragas']['faithfulness']
    if isinstance(a, dict):
        a = a['mean']
    
    print(f"\n  Faithfulness: {b:.4f} → {a:.4f} ({(a-b)/b*100:+.2f}%)")
    
    # Jawaban
    baseline_answer = data['baseline']['questions'][idx].get('answer', 'N/A')
    agentic_answer = data['agentic']['questions'][idx].get('answer', 'N/A')
    
    print(f"\n  Baseline (excerpt): {baseline_answer[:150]}...")
    print(f"  Agentic (excerpt): {agentic_answer[:150]}...")

print("\n" + "=" * 90)
print("RINGKASAN BUKTI")
print("=" * 90)

print(f"""
TOTAL BUKTI ITERATIVE RETRIEVAL:

1. IDX 3 (S2): 2 sub-questions, 1 previous query
   → Cuti akademik maksimal
   → Decompose berhasil

2. IDX 4 (S2): 2 sub-questions, 1 previous query
   → Grade nilai + LO
   → Decompose berhasil

3. IDX 5 (S2): 2 sub-questions, 2 previous queries, 1 ITERASI
   → 8 sertifikat + 6 kegiatan ilmiah
   → Loop berhasil (1 iterasi)

4. IDX 7 (S3): 2 sub-questions, 2 previous queries, 1 ITERASI
   → Alih jenjang D3→S1 + SCP
   → Loop berhasil (1 iterasi)

5. IDX 8 (S3): 3 sub-questions, 2 previous queries, 1 ITERASI
   → SKS min + Skripsi Internasional
   → Loop berhasil (1 iterasi), 3 sub-questions!

KESIMPULAN:
- 5 dari 9 query (55.6%) menggunakan iterative retrieval
- 3 query menggunakan loop (iterations > 0)
- Semua query S2 dan S3 dengan multiple intents menggunakan decompose
""")
