"""Find representative chunk — pure chromadb, no embedding."""
import os, sys

os.environ["LANGCHAIN_TRACING_V2"] = "false"
os.environ["LANGSMITH_TRACING"] = "false"

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CHROMA_DIR = os.path.join(SCRIPT_DIR, "data", "chroma_db")
COLLECTION = "npu_handbook"

import chromadb

client = chromadb.PersistentClient(path=CHROMA_DIR)
col = client.get_collection(name=COLLECTION)

results = col.get(include=["documents", "metadatas"])
pairs = list(zip(results["documents"], results["metadatas"]))

# Candidates: 1250-1400 chars, not image-only
candidates = [
    (doc, meta) for doc, meta in pairs
    if 1250 <= len(doc) <= 1400 and not doc.strip().startswith("![")
]

if candidates:
    doc, meta = candidates[0]
    print("=== CONTOH CHUNK REPRESENTATIF ===")
    print(f"Panjang: {len(doc)} karakter")
    print(f"H1: {meta.get('Header 1')}")
    print(f"H2: {meta.get('Header 2')}")
    print("--- ISI ---")
    print(doc)
else:
    print("Tidak ada kandidat di rentang 1250-1400, perlebar ke 1150-1500")
    candidates = [
        (doc, meta) for doc, meta in pairs
        if 1150 <= len(doc) <= 1500 and not doc.strip().startswith("![")
    ]
    if candidates:
        doc, meta = candidates[0]
        print(f"Panjang: {len(doc)} karakter (rentang diperlebar)")
        print(f"H1: {meta.get('Header 1')}")
        print(f"H2: {meta.get('Header 2')}")
        print("--- ISI ---")
        print(doc)
    else:
        print("Masih tidak ada. Cek 3 chunk terpanjang tanpa filter:")
        by_len = sorted(pairs, key=lambda x: len(x[0]), reverse=True)
        for doc, meta in by_len[:3]:
            print(f"  len={len(doc)}, H1={meta.get('Header 1','?')[:50]}")
            print(f"  preview: {doc[:150].replace(chr(10), ' ')}...")
            print()
