"""Find a representative chunk near the mean length."""
import os, sys
os.environ["LANGCHAIN_TRACING_V2"] = "false"
os.environ["LANGSMITH_TRACING"] = "false"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.ingest import load_chroma

store = load_chroma()
results = store._collection.get(include=["documents", "metadatas"])
pairs = list(zip(results["documents"], results["metadatas"]))

candidates = [
    (doc, meta) for doc, meta in pairs
    if 1250 <= len(doc) <= 1400 and not doc.strip().startswith("![")
]

if candidates:
    doc, meta = candidates[0]
    print("=== CONTOH CHUNK REPRESENTATIF (BARU) ===")
    print(f"Panjang: {len(doc)} karakter")
    print(f"H1: {meta.get('Header 1')}")
    print(f"H2: {meta.get('Header 2')}")
    print("--- ISI ---")
    print(doc)
else:
    print("Tidak ada kandidat di rentang ini, coba perlebar rentang")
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
        print("Masih tidak ada kandidat, coba jalankan tanpa filter panjang dan cek distribusi manual")
