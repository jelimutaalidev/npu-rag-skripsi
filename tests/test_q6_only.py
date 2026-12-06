"""Test Q6 individually to find where it hangs."""
import sys, time
sys.path.insert(0, '.')
sys.stdout = __import__('io').TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

print("[1/6] Loading components..."); sys.stdout.flush()
from src.evaluate import setup_pipeline_components
llm, retriever, _ = setup_pipeline_components()
print("[2/6] Components loaded."); sys.stdout.flush()

print("[3/6] Building agentic_fn..."); sys.stdout.flush()
from src.agentic_rag import build_agentic_rag
fn = build_agentic_rag(retriever, llm)
print("[4/6] Built."); sys.stdout.flush()

q = "Apa saja rincian spesifik dari 8 sertifikat kompetensi dan 6 partisipasi kegiatan ilmiah yang diwajibkan sebagai syarat mutlak agar mahasiswa dapat mengikuti Sidang Final Project?"
print(f"[5/6] Invoking... t={time.strftime('%H:%M:%S')}"); sys.stdout.flush()
r = fn(q)
print(f"[6/6] Done. t={time.strftime('%H:%M:%S')}"); sys.stdout.flush()
print(f"ANSWER ({len(r['answer'])} chars): {r['answer'][:300]}")
print(f"ITERATIONS: {r['iterations']}")
print(f"SUB_Q: {r.get('sub_questions', [])}")
