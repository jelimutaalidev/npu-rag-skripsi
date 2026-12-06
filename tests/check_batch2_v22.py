"""Check Q3 and Q4 answers in v2.2."""
import sys, json, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

with open("data/results/agentic/results.jsonl", encoding="utf-8") as f:
    for l in f:
        r = json.loads(l)
        if "tipikal" in r["question"] or "cuti" in r["question"]:
            print(f"Q: {r['question'][:60]}...")
            print(f"Ans ({len(r['answer'])} chars): {r['answer'][:500]}")
            print(f"Faith: {r.get('faithfulness', '?'):.4f} | Ctx prec: {r.get('context_precision', '?'):.4f} | Correctness: {r.get('answer_correctness', '?'):.4f}")
            print(f"Iter: {r.get('iterations', '?')} | Steps: {r.get('num_steps', '?')}")
            print(f"Tool calls: {len(r.get('tool_calls', []))}")
            for tc in r.get("tool_calls", []):
                print(f"  search: {tc.get('args',{}).get('query','')[:80]}")
            print()
