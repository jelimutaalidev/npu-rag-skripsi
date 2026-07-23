"""
Verifikasi: cari chunk '30 SKS' dan '2 tahun (4 semester)' di ChromaDB.
k=10, cuma 3 query — cepat.
"""
import os, sys, json
sys.stdout.reconfigure(encoding='utf-8')
os.environ['LANGSMITH_TRACING'] = 'false'
os.environ['LANGCHAIN_TRACING_V2'] = 'false'

sys.path.insert(0, r'E:\Dev\langchain-project\npu-rag-skripsi\.worktrees\fix-grade-sub-questions')
os.chdir(r'E:\Dev\langchain-project\npu-rag-skripsi\.worktrees\fix-grade-sub-questions')
from dotenv import load_dotenv
load_dotenv()
from src.ingest import load_chroma

vs = load_chroma()

logs = []

def log(msg=''):
    logs.append(str(msg))
    print(msg)

log('=== TASK 1: Cari chunk "30 SKS" di collection ===')
log('')

# Query 0: broad, langsung ke teks eksak
r = vs.as_retriever(search_kwargs={'k': 10})
find_q = 'jumlah kredit konversi yang diakui dalam program ini adalah sebanyak 30 SKS'
docs = r.invoke(find_q)
log(f'Query: {find_q}')
for i, doc in enumerate(docs):
    content = doc.page_content
    meta = doc.metadata
    has_30 = '30 sks' in content.lower()
    has_2 = '2 tahun' in content.lower()
    has_scp = 'scp' in content.lower()
    has_alih = 'alih jenjang' in content.lower()
    tags = []
    if has_30: tags.append('30SKS')
    if has_2: tags.append('2TAHUN')
    if has_scp: tags.append('SCP')
    if has_alih: tags.append('ALIH')
    tag_str = f' <<<{" ".join(tags)}>>>' if tags else ''
    log(f'  [{i}] ({len(content)}c){tag_str}')
    log(f'       h1={meta.get("Header 1","")[:60]}')
    log(f'       content: {content[:500]}')
    log('')

log('=== TASK 2: Query persaingan rank ===')
log('')

for qi, q in enumerate([
    'SCP Internship konversi SKS total',
    'alih jenjang D3 S1 SCP MBKM masa studi minimal tahun',
    'konversi SKS maksimal 30',
]):
    log(f'Query {qi+1}: "{q}"')
    docs = r.invoke(q)
    log(f'  Retrieved {len(docs)} docs:')
    for i in range(min(10, len(docs))):
        doc = docs[i]
        content = doc.page_content.lower()
        meta = doc.metadata
        tags = []
        if '30 sks' in content: tags.append('30SKS')
        if '2 tahun' in content: tags.append('2TAHUN')
        if 'konversi' in content: tags.append('KONV')
        if 'scp' in content: tags.append('SCP')
        if 'alih jenjang' in content: tags.append('ALIH')
        tag_str = f' <<<{" ".join(tags)}>>>' if tags else ''
        log(f'  [{i}] rank {i}{tag_str}  {doc.page_content[:200]}')
        log(f'       h1={meta.get("Header 1","")[:40]}')
    log('')

log('=== DONE ===')

with open(r'E:\Dev\langchain-project\npu-rag-skripsi\.worktrees\fix-grade-sub-questions\_verify_results.txt', 'w', encoding='utf-8') as f:
    f.write('\n'.join(logs))
