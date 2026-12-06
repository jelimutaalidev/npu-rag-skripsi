import json, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

with open('data/results/results_FINAL.json', encoding='utf-8') as f:
    data = json.load(f)

with open('data/eval/eval_questions.jsonl', encoding='utf-8') as f:
    eval_qs = [json.loads(line) for line in f]

print("=" * 90)
print("VERIFIKASI ITERATIVE RETRIEVAL PADA SEMUA QUERY")
print("=" * 90)

print(f"\n{'Idx':<5} {'Cat':<5} {'Iter':<6} {'SubQ':<6} {'PrevQ':<7} {'Faith B':<10} {'Faith A':<10} {'Delta':<10}")
print("-" * 70)

cats = {0:'S1',1:'S1',2:'S1',3:'S2',4:'S2',5:'S2',6:'S3',7:'S3',8:'S3'}

evidence = []

for i in range(9):
    q = data['agentic']['questions'][i]
    iters = q.get('iterations', 0)
    sub_q = len(q.get('sub_questions', []))
    prev_q = len(q.get('previous_queries', []))
    
    b = data['baseline']['questions'][i]['ragas']['faithfulness']
    a = data['agentic']['questions'][i]['ragas']['faithfulness']
    if isinstance(a, dict):
        a = a['mean']
    delta = a - b
    
    cat = cats[i]
    
    # Cek apakah ada bukti iterative
    has_evidence = False
    reasons = []
    
    if iters and iters > 1:
        has_evidence = True
        reasons.append(f"iterasi={iters}")
    if sub_q > 0:
        has_evidence = True
        reasons.append(f"sub_q={sub_q}")
    if prev_q > 1:
        has_evidence = True
        reasons.append(f"prev_q={prev_q}")
    
    marker = " ← BUKTI" if has_evidence else ""
    print(f"{i:<5} {cat:<5} {str(iters):<6} {sub_q:<6} {prev_q:<7} {b:<10.4f} {a:<10.4f} {delta:<+10.4f}{marker}")
    
    if has_evidence:
        evidence.append({
            'idx': i,
            'cat': cat,
            'iterations': iters,
            'sub_questions': sub_q,
            'previous_queries': prev_q,
            'reasons': reasons,
            'question': eval_qs[i]['question'][:80]
        })

print("\n" + "=" * 90)
print("BUKTI ITERATIVE RETRIEVAL DITEMUKAN PADA:")
print("=" * 90)

for ev in evidence:
    print(f"\nIDX {ev['idx']} ({ev['cat']})")
    print(f"  Pertanyaan: {ev['question']}...")
    print(f"  Iterations: {ev['iterations']}")
    print(f"  Sub-questions: {ev['sub_questions']}")
    print(f"  Previous queries: {ev['previous_queries']}")
    print(f"  Bukti: {', '.join(ev['reasons'])}")

print("\n" + "=" * 90)
print("KESIMPULAN")
print("=" * 90)
print(f"\nTotal query dengan bukti iterative retrieval: {len(evidence)} dari 9")
print(f"Query tanpa bukti: {9 - len(evidence)}")
