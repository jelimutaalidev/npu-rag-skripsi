"""Test Q5 individually to find where it hangs."""
import sys, json, time
sys.path.insert(0, '.')
sys.stdout = __import__('io').TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

print("[1/6] Loading components...")
from src.evaluate import setup_pipeline_components
llm, retriever, _ = setup_pipeline_components()
print("[2/6] Components loaded.")

print("[3/6] Building agentic_fn...")
from src.agentic_rag import build_agentic_rag
fn = build_agentic_rag(retriever, llm)
print("[4/6] Built.")

q = "Apa saja grade nilai yang menentukan seorang mahasiswa dinyatakan lulus dalam suatu mata kuliah, dan evaluasi ujian apa saja yang secara spesifik diwajibkan untuk memenuhi target 4 Learning Outcomes (LO)?"
print(f"[5/6] Invoking... t={time.strftime('%H:%M:%S')}")
sys.stdout.flush()
r = fn(q)
print(f"[6/6] Done. t={time.strftime('%H:%M:%S')}")
print(f"ANSWER: {r['answer'][:200]}")
print(f"ITERATIONS: {r['iterations']}")
print(f"NUM_STEPS: {r['num_steps']}")
print(f"SUB_Q: {r.get('sub_questions', [])}")
