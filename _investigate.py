"""
Investigasi Kasus A (idx 7) dan Kasus B (idx 2) atas rekomendasi Claude.
"""
import os, sys, json
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, r'E:\Dev\langchain-project\npu-rag-skripsi\.worktrees\fix-grade-sub-questions')
os.chdir(r'E:\Dev\langchain-project\npu-rag-skripsi\.worktrees\fix-grade-sub-questions')
os.environ['LANGSMITH_TRACING'] = 'false'
os.environ['LANGCHAIN_TRACING_V2'] = 'false'

from dotenv import load_dotenv
load_dotenv()
from src.ingest import load_chroma
from src.conventional_rag import conventional_rag
from langchain_groq import ChatGroq
from langchain_core.rate_limiters import InMemoryRateLimiter

vs = load_chroma()
retriever = vs.as_retriever(search_kwargs={'k': 10})
rpm = InMemoryRateLimiter(requests_per_second=30/60, check_every_n_seconds=0.1, max_bucket_size=30)
llm = ChatGroq(model='openai/gpt-oss-120b', temperature=0, rate_limiter=rpm)

def print_sep(t):
    print(f'\n{"="*70}')
    print(f'  {t}')
    print(f'{"="*70}')

# ════════════════════════════════════════════
# KASUS A: Vector DB cross-check idx 7
# ════════════════════════════════════════════
print_sep('KASUS A: Cross-check Vector DB — idx 7')

QUERIES_A = [
    'Study Completion Program alih jenjang tahun minimal konversi SKS',
    'SCP MBKM Mandiri masa studi minimal tahun semester',
    'konversi SKS maksimal 30 Study Completion Program',
]

for q in QUERIES_A:
    print(f'\nQuery: {q}')
    docs = retriever.invoke(q)
    print(f'  Retrieved {len(docs)} docs:')
    for i, doc in enumerate(docs):
        content = doc.page_content
        meta = doc.metadata
        has_2tahun = '2 tahun' in content.lower() or '2tahun' in content.lower()
        has_4sem = '4 semester' in content.lower() or '4semester' in content.lower()
        has_30sks = '30 sks' in content.lower() or '30sks' in content.lower()
        has_konversi = 'konversi' in content.lower()
        tags = []
        if has_2tahun: tags.append('2TAHUN')
        if has_4sem: tags.append('4SEMESTER')
        if has_30sks: tags.append('30SKS')
        if has_konversi: tags.append('KONVERSI')
        tag_str = f' <<<{" ".join(tags)}>>>' if tags else ''
        print(f'  [{i}] h1={meta.get("Header 1","")[:50]} h2={meta.get("Header 2","")[:40]} h3={meta.get("Header 3","")[:30]}')
        print(f'       {content[:250]}...{tag_str}')

# ════════════════════════════════════════════
# KASUS A: Baseline contexts idx 7 (k=3)
# ════════════════════════════════════════════
print_sep('KASUS A: Baseline contexts — idx 7 (k=3)')

retriever3 = vs.as_retriever(search_kwargs={'k': 3})
q7 = 'Apabila seorang mahasiswa alih jenjang dari D3 ke S1 ingin mengikuti Study Completion Program (SCP) MBKM Mandiri jalur Internship, berapa tahun minimal ia wajib berkuliah di kampus ini dan berapa total konversi SKS maksimal yang akan ia dapatkan dari SCP tersebut?'
docs = retriever3.invoke(q7)
print(f'Retrieved {len(docs)} docs (k=3):')
for i, doc in enumerate(docs):
    content = doc.page_content
    meta = doc.metadata
    has_2tahun = '2 tahun' in content.lower()
    has_4sem = '4 semester' in content.lower()
    has_30sks = '30 sks' in content.lower()
    print(f'  [{i}] ({len(content)} chars) h1={meta.get("Header 1","")}')
    print(f'       HasInfo: 2tahun={has_2tahun} 4sem={has_4sem} 30sks={has_30sks}')
    print(f'       {content[:400]}')
    print()

# ════════════════════════════════════════════
# KASUS B: Reconstruct idx 2 run 2
# ════════════════════════════════════════════
print_sep('KASUS B: Extract + reconstruct idx 2 contexts')

results_path = r'E:\Dev\langchain-project\npu-rag-skripsi\.worktrees\fix-grade-sub-questions\data\results\chunk2000\results.json'
with open(results_path, 'r', encoding='utf-8') as f:
    results = json.load(f)

r2 = [r for r in results if r['idx'] == 2][0]
ar2 = r2['agentic_runs'][1]  # run 2 (0-indexed)

print(f'Question: {r2["question"]}')
print(f'Run 2 iterations: {ar2["iterations"]}')
print(f'Sub-questions: {ar2["sub_questions"]}')
print(f'Main intent: {ar2["main_intent"]}')
print(f'Queries: {ar2["previous_queries"]}')
print(f'Contexts count: {len(ar2.get("contexts", []))}')
for ci, ctx in enumerate(ar2.get('contexts', [])):
    print(f'\n  Context {ci} ({len(ctx)} chars):')
    print(f'    {ctx[:800]}')

# Reconstruct synthesize_answer prompt
SYNTHESIZE_PROMPT = """Anda adalah asisten QA untuk Buku Pedoman Akademik Universitas Nusa Putra.

Gunakan konteks berikut untuk menjawab pertanyaan.

ATURAN:
1. HANYA gunakan fakta yang EKSPLISIT dalam konteks.
2. DILARANG KERAS menggunakan tabel markdown. Hanya gunakan paragraf atau numbered list (1. 2. 3.) jika ada beberapa poin.
3. Jika informasi tidak ada di konteks, tulis: "Tidak ditemukan informasi mengenai [topik]."
4. Jawab per sub-pertanyaan secara terpisah.
5. Jawab dalam Bahasa Indonesia.
6. Berikan jawaban yang informatif -- jelaskan dengan kalimat utuh, jangan cuma satu kata.

Pertanyaan: {question}
Konteks: {context}

Jawaban:"""

context_joined = '\n\n'.join(ar2.get('contexts', []))
reconstructed_prompt = SYNTHESIZE_PROMPT.format(
    question=r2['question'],
    context=context_joined,
)
print(f'\n  Reconstructed SYNTHESIZE prompt ({len(reconstructed_prompt)} chars):')
print(f'    {reconstructed_prompt[:1500]}')
print(f'\n  Actual answer: {ar2["answer"]}')

print('\n\n=== INVESTIGASI SELESAI ===')
