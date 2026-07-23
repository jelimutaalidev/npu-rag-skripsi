"""Diagnostic: pure chromadb, no embedding init. READ-ONLY."""
import os, sys, statistics

os.environ["LANGCHAIN_TRACING_V2"] = "false"
os.environ["LANGSMITH_TRACING"] = "false"

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CHROMA_DIR = os.path.join(SCRIPT_DIR, "data", "chroma_db")
COLLECTION = "npu_handbook"

import chromadb

client = chromadb.PersistentClient(path=CHROMA_DIR)
col = client.get_collection(name=COLLECTION)

print(f"collection.count() = {col.count()}")
print(f"collection.metadata = {col.metadata}")
print()

# Fetch ALL documents
data = col.get(include=["documents", "metadatas"])
docs = data["documents"]
metas = data["metadatas"]
n = len(docs)
print(f"Fetched {n} documents")
print()

# Length stats
lengths = [len(d) if d else 0 for d in docs]
print("=== CHUNK LENGTH STATS ===")
print(f"  total:  {n}")
print(f"  min:    {min(lengths)}")
print(f"  max:    {max(lengths)}")
print(f"  mean:   {statistics.mean(lengths):.1f}")
print(f"  median: {statistics.median(lengths):.1f}")
print(f"  stdev:  {statistics.stdev(lengths):.1f}")
print()

# Distribution
print("=== LENGTH DISTRIBUTION ===")
for lo, hi in [(0,500),(500,1000),(1000,1500),(1500,2000),(2000,2500),(2500,5000)]:
    c = sum(1 for l in lengths if lo <= l < hi)
    print(f"  [{lo:5d},{hi:5d}): {c:3d}")
print()

# Header 3 check
has_h3 = any(m and "Header 3" in m for m in metas)
print(f"Has Header 3 metadata: {has_h3}")

# Sample docs
print()
print("=== SAMPLE CHUNKS (first 3) ===")
for i in range(min(3, n)):
    preview = docs[i][:120].replace("\n", "\\n") if docs[i] else ""
    print(f"  [{i}] len={lengths[i]}, H1={metas[i].get('Header 1','?')[:40]}, preview: {preview}...")
