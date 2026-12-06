"""Run batch 3 (Q5+Q6) pipeline directly, no RAGAS scoring yet."""
import sys, json, time
sys.path.insert(0, '.')
sys.stdout = __import__('io').TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = __import__('io').TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

print("Loading eval questions...")
questions = []
with open("data/eval/eval_questions.jsonl", encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if line and line.startswith("{"):
            questions.append(json.loads(line))
print(f"Loaded {len(questions)} questions")

existing = set()
import os
if os.path.exists("data/results/agentic/results.jsonl"):
    with open("data/results/agentic/results.jsonl", encoding="utf-8") as f:
        for l in f:
            existing.add(json.loads(l)["question"])

new_qs = [q for q in questions if q["question"] not in existing][:2]
print(f"New questions: {len(new_qs)}")
for q in new_qs:
    print(f"  - {q['question'][:60]}...")

print("Loading components...")
from src.evaluate import setup_pipeline_components
llm, retriever, _ = setup_pipeline_components()

print("Building agentic...")
from src.agentic_rag import build_agentic_rag
fn = build_agentic_rag(retriever, llm)

print("Running pipeline...")
for i, q in enumerate(new_qs):
    print(f"  [{i+1}/2] t={time.strftime('%H:%M:%S')}")
    sys.stdout.flush()
    r = fn(q["question"])
    print(f"    Done. answer={len(r['answer'])} chars, iter={r['iterations']}, steps={r['num_steps']}")
    print(f"    sub_questions: {r.get('sub_questions', [])}")
    if r.get('sub_answers'):
        print(f"    sub_answers: {r.get('sub_answers')}")
    sys.stdout.flush()
print("Pipeline done.")
