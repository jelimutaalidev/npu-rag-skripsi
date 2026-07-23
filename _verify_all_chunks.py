"""
Scan ALL chunks in ChromaDB for "30 sks" and "konversi" keywords.
No limit — use collection.count() first, then get() all.
"""
import os, sys
sys.stdout.reconfigure(encoding='utf-8')
os.environ['LANGSMITH_TRACING'] = 'false'
os.environ['LANGCHAIN_TRACING_V2'] = 'false'

sys.path.insert(0, r'E:\Dev\langchain-project\npu-rag-skripsi\.worktrees\fix-grade-sub-questions')
os.chdir(r'E:\Dev\langchain-project\npu-rag-skripsi\.worktrees\fix-grade-sub-questions')
from dotenv import load_dotenv
load_dotenv()
from src.ingest import load_chroma

vs = load_chroma()
col = vs._collection

# 1. Dapatkan TOTAL count
total = col.count()
print(f"=== Collection count: {total} chunks ===")

# 2. Ambil SEMUA chunk — no limit
all_data = col.get()
n = len(all_data['ids'])
print(f"=== Retrieved {n} chunk documents ===")
assert n == total, f"MISMATCH: count={total} but got={n}"

# 3. Scan EVERY chunk untuk "30 sks"
found_30sks = []
found_konversi_scp = []
for i in range(n):
    content = all_data['documents'][i]
    meta = all_data['metadatas'][i]
    h1 = (meta.get('Header 1','') or '').strip()
    h2 = (meta.get('Header 2','') or '').strip()
    
    # Cari "30 sks"
    if '30 sks' in content.lower():
        found_30sks.append({
            'idx': i,
            'h1': h1,
            'h2': h2,
            'length': len(content),
            'content': content
        })
    
    # Cari "konversi" dalam konteks SCP
    cl = content.lower()
    if 'konversi' in cl:
        # Konteks sekitar kata "konversi"
        kw_pos = cl.find('konversi')
        context = content[max(0,kw_pos-80):kw_pos+150]
        found_konversi_scp.append({
            'idx': i,
            'h1': h1,
            'h2': h2,
            'length': len(content),
            'context': context
        })

print(f"\n=== CHUNKS WITH '30 sks' === {len(found_30sks)}")
for r in found_30sks:
    print(f"\n  Chunk [{r['idx']}] h1='{r['h1']}' h2='{r['h2']}' ({r['length']}c)")
    print(f"  FULL CONTENT:")
    print(r['content'])
    print("  ---END---")

print(f"\n=== CHUNKS WITH 'konversi' (SAMPAI 10 TERAKHIR) ===")
for r in found_konversi_scp[-10:]:
    print(f"\n  Chunk [{r['idx']}] h1='{r['h1']}' h2='{r['h2']}' ({r['length']}c)")
    print(f"  Context: ...{r['context']}...")
print(f"\n  (Total konversi matches: {len(found_konversi_scp)})")

# 4. Cari juga chunk yang mengandung teks intro 2.7.2
print(f"\n=== CHUNKS WITH 'STUDY COMPLETION PROGRAM' in h2 ===")
for i in range(n):
    content = all_data['documents'][i]
    meta = all_data['metadatas'][i]
    h1 = (meta.get('Header 1','') or '').strip()
    h2 = (meta.get('Header 2','') or '').strip()
    if 'STUDY COMPLETION PROGRAM' in h2.upper():
        print(f"\n  Chunk [{i}] h1='{h1}' h2='{h2}' ({len(content)}c)")
        print(f"  30sks={'30 sks' in content.lower()}")
        print(f"  FULL CONTENT:")
        print(content)
        print("  ---END---")

print("\n=== DONE ===")
