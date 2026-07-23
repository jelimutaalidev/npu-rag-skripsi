import os, sys, json
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.getcwd())
from dotenv import load_dotenv
load_dotenv()
from src.ingest import get_embeddings, COLLECTION_NAME
from langchain_chroma import Chroma

embeddings = get_embeddings()
vs = Chroma(
    collection_name=COLLECTION_NAME,
    embedding_function=embeddings,
    persist_directory='data/chroma_db',
)

count = vs._collection.count()
print('Total chunks:', count)
print()

# 1) Find ALL chunks related to UNSUR ORGANISASI MAHASISWA / UKM
print('=' * 70)
print('CHUNKS containing "ORGANISASI MAHASISWA" or "UKM"')
print()
all_meta = vs._collection.get(include=['metadatas', 'documents'])
chunks = [(all_meta['metadatas'][i], all_meta['documents'][i]) for i in range(len(all_meta['metadatas']))]

ukm_chunks = []
for i, (meta, doc) in enumerate(chunks):
    h1 = str(meta.get('Header 1', ''))
    h2 = str(meta.get('Header 2', ''))
    doc_lower = doc.lower()
    if 'organisasi mahasiswa' in doc_lower or 'ukm' in doc_lower or 'unsur organisasi' in doc_lower:
        ukm_chunks.append((i, meta, doc))
        print(f'--- Chunk #{i+1} ---')
        print(f'  Len: {len(doc)}')
        print(f'  H1: {h1[:80]}')
        print(f'  H2: {h2[:80]}')
        # Show full content
        print(f'  Content ({len(doc)} chars):')
        print(doc)
        print()

# 2) Top 5 largest chunks
print('=' * 70)
print('TOP 5 LARGEST CHUNKS')
print()
sizes = [(len(doc), i, meta, doc) for i, (meta, doc) in enumerate(chunks)]
sizes.sort(key=lambda x: x[0], reverse=True)
for rank, (sz, i, meta, doc) in enumerate(sizes[:5]):
    h1 = str(meta.get('Header 1', ''))
    h2 = str(meta.get('Header 2', ''))
    doc_lower = doc.lower()
    # Count distinct H3-level topics
    topic_count = doc.count('####') + doc.count('###')
    topics = []
    if 'sertifikat' in doc_lower: topics.append('sertifikat')
    if 'kegiatan ilmiah' in doc_lower: topics.append('kegiatan_ilmiah')
    if 'reguler' in doc_lower: topics.append('reguler')
    if 'blended' in doc_lower: topics.append('blended')
    if 'internasional' in doc_lower: topics.append('internasional')
    if 'ukm' in doc_lower or 'organisasi mahasiswa' in doc_lower: topics.append('UKM')
    if 'kkn' in doc_lower: topics.append('KKN')
    if 'mbkm' in doc_lower: topics.append('MBKM')
    if 'skripsi' in doc_lower: topics.append('skripsi')
    if 'cuti' in doc_lower: topics.append('cuti')
    if 'sks' in doc_lower: topics.append('SKS')
    if 'beasiswa' in doc_lower: topics.append('beasiswa')
    if 'scp' in doc_lower: topics.append('SCP')
    print(f'[#{i+1}] len={sz} | H1={h1[:50]} | H2={h2[:50]}')
    print(f'       ###/#### count={topic_count} | topics={topics}')
    # Show first 300 chars and last 300 chars
    print(f'       START: {doc[:300].replace(chr(10), " | ")}')
    print(f'       END:   {doc[-300:].replace(chr(10), " | ")}')
    print()

# 3) Show chunk #264 equivalent (large chunk near 2000 chars)
print('=' * 70)
print('CHUNKS > 1900 chars (near chunk_size limit)')
print()
for rank, (sz, i, meta, doc) in enumerate(sizes):
    if sz >= 1900:
        h1 = str(meta.get('Header 1', ''))
        h2 = str(meta.get('Header 2', ''))
        print(f'[#{i+1}] len={sz} | H1={h1[:60]} | H2={h2[:60]}')
        print(f'       START: {doc[:200].replace(chr(10), " | ")}')
        print(f'       END:   {doc[-200:].replace(chr(10), " | ")}')
        print()

# 4) Specifically find section 2.2.1 content
print('=' * 70)
print('SECTION 2.2.1 (class types) chunks')
print()
for i, (meta, doc) in enumerate(chunks):
    h1 = str(meta.get('Header 1', ''))
    h2 = str(meta.get('Header 2', ''))
    if '2.2.1' in h1 or '2.2.1' in h2 or 'TIPIKAL' in h1.upper() or 'TIPIKAL' in h2.upper():
        doc_lower = doc.lower()
        print(f'[#{i+1}] len={len(doc)} | H1={h1[:60]} | H2={h2[:60]}')
        has_reg = 'reguler' in doc_lower
        has_ble = 'blended' in doc_lower
        has_int = 'internasional' in doc_lower
        has_mix = 'kelas internasional' in doc_lower
        print(f'       has_reguler={has_reg} has_blended={has_ble} has_internasional={has_int}')
        print(f'       PREVIEW: {doc[:400].replace(chr(10), " | ")}')
        print()

# 5) Section 2.10 content
print('=' * 70)
print('SECTION 2.10 (scientific competence) chunks')
print()
for i, (meta, doc) in enumerate(chunks):
    h1 = str(meta.get('Header 1', ''))
    h2 = str(meta.get('Header 2', ''))
    if ('2.10' in h1 or '2.10' in h2 or 'SCIENTIFIC COMPETENCE' in h1.upper()):
        doc_lower = doc.lower()
        has_sertifikat = 'sertifikat kompetensi' in doc_lower or '8 sertifikat' in doc_lower
        has_kegiatan = 'kegiatan ilmiah' in doc_lower or '6 kegiatan' in doc_lower
        print(f'[#{i+1}] len={len(doc)} | H1={h1[:60]} | H2={h2[:60][:60]}')
        print(f'       has_sertifikat={has_sertifikat} has_kegiatan={has_kegiatan}')
        if has_sertifikat and has_kegiatan:
            print('       *** BOTH in ONE chunk!')
        print(f'       PREVIEW: {doc[:500].replace(chr(10), " | ")}')
        print()
