"""Quick test v2.2 fixes on Q4 and Q8."""
import sys, json, io, time
sys.path.insert(0, '.')
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

from src.evaluate import setup_pipeline_components
from src.agentic_rag import build_agentic_rag

llm, retriever, _ = setup_pipeline_components()
fn = build_agentic_rag(retriever, llm)

questions = []
with open("data/eval/eval_questions.jsonl", encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if line and line.startswith("{"):
            questions.append(json.loads(line))

for idx in [3, 7]:
    q = questions[idx]
    print(f"\n{'='*60}")
    print(f"Q{idx+1}: {q['question'][:70]}...")
    t0 = time.time()
    r = fn(q["question"])
    elapsed = time.time() - t0
    print(f"Time: {elapsed:.1f}s | Iterations: {r['iterations']} | Steps: {r['num_steps']}")
    sqs = r.get("sub_questions", [])
    print(f"Sub-questions ({len(sqs)}): {[s[:60] for s in sqs]}")
    print(f"Answer ({len(r['answer'])} chars):")
    print(r["answer"][:400])
    print(f"\nTool calls: {len(r.get('tool_calls', []))}")
    for tc in r.get("tool_calls", []):
        qry = tc.get("args", {}).get("query", "")[:80]
        print(f"  -> search_handbook: {qry}")
    print(f"\nGround truth: {q['ground_truth'][:150]}")
