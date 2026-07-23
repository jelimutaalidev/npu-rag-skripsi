"""
Verifikasi: cari chunk '30 SKS' + '2 tahun (4 semester)' di ChromaDB
dan test query rank dengan k=10.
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
retriever_k10 = vs.as_retriever(search_kwargs={'k': 30})  # pull 30 to see rank depth

output = []

def log(msg=''):
    output.append(str(msg))
    print(msg)

# ════════════════════════════════════════════
# TASK 1: Cari chunk "30 SKS" — intro umum 2.7.2
# ════════════════════════════════════════════
log('=' * 70)
log('TASK 1: Cari chunk yg mengandung "30 SKS" di collection')
log('=' * 70)
log('')

# Search with very broad query to find the 30 SKS chunk
find_query = 'jumlah kredit konversi yang diakui dalam program ini adalah sebanyak 30 SKS'
docs = retriever_k10.invoke(find_query)
log(f'Broad query (k=30): "{find_query[:60]}..."')
log(f'Total docs retrieved: {len(docs)}')
log('')

found_30sks = False
for i, doc in enumerate(docs):
    content = doc.page_content
    meta = doc.metadata
    if '30 sks' in content.lower() or '30sks' in content.lower():
        found_30sks = True
        log(f'>>> FOUND 30SKS at rank [{i}] ({len(content)} chars)')
        log(f'    h1={meta.get("Header 1","")}')
        log(f'    h2={meta.get("Header 2","")}')
        log(f'    h3={meta.get("Header 3","")}')
        log(f'    Content:')
        log(content)
        log('')

if not found_30sks:
    log('*** 30 SKS TIDAK DITEMUKAN di 30 chunk pertama ***')
    # Show context: what DID we get?
    log('Top 5 chunks instead:')
    for i in range(min(5, len(docs))):
        log(f'  [{i}] h1={docs[i].metadata.get("Header 1","")} h2={docs[i].metadata.get("Header 2","")}')
        log(f'       {docs[i].page_content[:200]}')

# ════════════════════════════════════════════
# TASK 2: Query rank test — SCP Internship variants
# ════════════════════════════════════════════
log('')
log('=' * 70)
log('TASK 2: Query rank test — apakah chunk 30 SKS muncul di top-10?')
log('=' * 70)

QUERIES = [
    'SCP Internship konversi SKS total',
    'MBKM NPU Study Completion Program 30 SKS',
    'konversi SKS program SCP MBKM Mandiri total maksimal',
    'alih jenjang D3 S1 SCP MBKM konversi SKS maksimal',
]

for qi, q in enumerate(QUERIES):
    log(f'')
    log(f'Query {qi+1}: "{q}"')
    docs = retriever_k10.invoke(q)
    log(f'  Retrieved {len(docs)} docs (k=30, showing top 10)')
    
    found_30sks_at = None
    found_2tahun_at = None
    for i in range(min(10, len(docs))):
        doc = docs[i]
        content = doc.page_content.lower()
        meta = doc.metadata
        tags = []
        if '30 sks' in content: tags.append('30SKS')
        if '2 tahun' in content: tags.append('2TAHUN')
        if 'konversi' in content: tags.append('KONVERSI')
        if 'alih jenjang' in content: tags.append('ALIH')
        if tags:
            if '30SKS' in tags: found_30sks_at = i
            if '2TAHUN' in tags: found_2tahun_at = i
        tag_str = f' [[{" ".join(tags)}]]' if tags else ''
        log(f'  [{i}] rank {i}{tag_str} h1={meta.get("Header 1","")[:50]} h2={meta.get("Header 2","")[:30]}')
        log(f'       {doc.page_content[:150]}')
    
    log(f'  30SKS rank: {found_30sks_at if found_30sks_at is not None else "NOT IN TOP-10"}')
    log(f'  2TAHUN rank: {found_2tahun_at if found_2tahun_at is not None else "NOT IN TOP-10"}')

# ════════════════════════════════════════════
# TASK 3: Persaingan rank — 2 Tahun vs SCP chunks
# ════════════════════════════════════════════
log('')
log('=' * 70)
log('TASK 3: Rank kompetisi — "2 tahun" vs SCP chunks')
log('=' * 70)

Q3_QUERIES = [
    'alih jenjang D3 S1 SCP MBKM Mandiri Internship minimal masa studi',
    'mahasiswa alih jenjang D3 ke S1 Study Completion Program lama studi',
]

for qi, q in enumerate(Q3_QUERIES):
    log(f'')
    log(f'Query {qi+1}: "{q}"')
    docs = retriever_k10.invoke(q)
    log(f'  Retrieved {len(docs)} docs (showing all up to 15):')
    
    for i in range(min(15, len(docs))):
        doc = docs[i]
        content = doc.page_content.lower()
        meta = doc.metadata
        h1 = meta.get("Header 1","")
        h2 = meta.get("Header 2","")
        
        tags = []
        if '2 tahun' in content: tags.append('2TAHUN')
        if '30 sks' in content: tags.append('30SKS')
        if 'scp' in content or 'mbkm' in content: tags.append('SCP')
        if 'alih jenjang' in content: tags.append('ALIH')
        if 'konversi' in content: tags.append('KONVERSI')
        tag_str = f' [[{" ".join(tags)}]]' if tags else ''
        log(f'  [{i}]{tag_str} h1={h1[:60]}')
        log(f'       {doc.page_content[:200]}')

# Summary
log('')
log('=' * 70)
log('SUMMARY')
log('=' * 70)

# Write to file
with open(r'E:\Dev\langchain-project\npu-rag-skripsi\.worktrees\fix-grade-sub-questions\_verify_output.txt', 'w', encoding='utf-8') as f:
    f.write('\n'.join(output))
print('\nDone. Written to _verify_output.txt')
