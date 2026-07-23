"""Diagnostic: verify chunking config vs actual ChromaDB collection state. READ-ONLY."""
import os, sys, statistics
os.environ["LANGCHAIN_TRACING_V2"] = "false"
os.environ["LANGSMITH_TRACING"] = "false"

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(_SCRIPT_DIR)
sys.path.insert(0, _SCRIPT_DIR)

from dotenv import load_dotenv
load_dotenv()

import chromadb
from src.ingest import COLLECTION_NAME, CHUNKING_CONFIG

# --- 1. Read current config ---
print("=" * 60)
print("1. CHUNKING CONFIG (from src/ingest.py)")
print("=" * 60)
print(f"  chunk_size:    {CHUNKING_CONFIG['chunk_size']}")
print(f"  chunk_overlap: {CHUNKING_CONFIG['chunk_overlap']}")
print(f"  headers:       {CHUNKING_CONFIG['headers_to_split_on']}")
print()

# --- 2. Open ChromaDB directly (no embedding needed for stats) ---
PERSIST_DIR = "data/chroma_db"
client = chromadb.PersistentClient(path=PERSIST_DIR)
collection = client.get_collection(name=COLLECTION_NAME)

total_chunks = collection.count()
print("=" * 60)
print("2. COLLECTION METADATA")
print("=" * 60)
meta = collection.metadata
print(f"  collection name: {COLLECTION_NAME}")
print(f"  metadata: {meta}")
print()

# --- 3. Fetch all documents and compute length stats ---
print("=" * 60)
print("3. CHUNK LENGTH STATISTICS")
print("=" * 60)

# ChromaDB get() max_results defaults to limited; fetch all
all_docs = collection.get(include=["documents", "metadatas"])
documents = all_docs["documents"]
metadatas = all_docs["metadatas"]
n = len(documents)
print(f"  Total chunks fetched: {n}")
print(f"  Collection.count():   {total_chunks}")
print()

lengths = [len(d) if d else 0 for d in documents]
print(f"  Min length:    {min(lengths)} chars")
print(f"  Max length:    {max(lengths)} chars")
print(f"  Mean length:   {statistics.mean(lengths):.1f} chars")
print(f"  Median length: {statistics.median(lengths):.1f} chars")
print(f"  Stdev:         {statistics.stdev(lengths):.1f} chars")
print()

# --- 4. Distribution analysis ---
print("=" * 60)
print("4. LENGTH DISTRIBUTION")
print("=" * 60)
buckets = [(0, 500), (500, 1000), (1000, 1500), (1500, 2000), (2000, 2500), (2500, 5000)]
for lo, hi in buckets:
    count = sum(1 for l in lengths if lo <= l < hi)
    bar = "#" * min(count, 60)
    print(f"  [{lo:5d}, {hi:5d}): {count:3d}  {bar}")
print()

# --- 5. Chunks exceeding configured chunk_size ---
print("=" * 60)
print("5. CHUNKS EXCEEDING chunk_size={}".format(CHUNKING_CONFIG["chunk_size"]))
print("=" * 60)
exceeding = [(i, l) for i, l in enumerate(lengths) if l > CHUNKING_CONFIG["chunk_size"]]
print(f"  Count exceeding chunk_size: {len(exceeding)} / {n}")
if exceeding:
    print("  Indices and lengths:")
    for idx, l in exceeding[:10]:
        preview = documents[idx][:80].replace("\n", " ") if documents[idx] else ""
        print(f"    idx={idx}, len={l}, preview: {preview}...")
else:
    print("  None found.")
print()

# --- 6. Sample headers distribution ---
print("=" * 60)
print("6. HEADER METADATA DISTRIBUTION")
print("=" * 60)
h1_counts = {}
h2_counts = {}
for m in metadatas:
    h1 = m.get("Header 1", "N/A") if m else "N/A"
    h2 = m.get("Header 2", "N/A") if m else "N/A"
    h1_counts[h1] = h1_counts.get(h1, 0) + 1
    h2_counts[h2] = h2_counts.get(h2, 0) + 1

print(f"  Unique Header 1 values: {len(h1_counts)}")
for h, c in sorted(h1_counts.items(), key=lambda x: -x[1])[:15]:
    print(f"    [{c:3d}] {h[:80]}")
print(f"  Unique Header 2 values: {len(h2_counts)}")
for h, c in sorted(h2_counts.items(), key=lambda x: -x[1])[:15]:
    print(f"    [{c:3d}] {h[:80]}")
print()

# --- 7. Check if Header 3 metadata exists (would indicate old H1+H2+H3 chunking) ---
has_h3 = any(m and "Header 3" in m for m in metadatas)
print("=" * 60)
print("7. HEADER 3 METADATA CHECK")
print("=" * 60)
print(f"  Any chunks with Header 3 metadata: {has_h3}")
if has_h3:
    h3_count = sum(1 for m in metadatas if m and "Header 3" in m)
    print(f"  Count: {h3_count}")
print()

# --- 8. Conclusion ---
print("=" * 60)
print("8. CONSISTENCY ANALYSIS")
print("=" * 60)
cs = CHUNKING_CONFIG["chunk_size"]
print(f"  Configured chunk_size: {cs}")
print(f"  Actual max chunk len:  {max(lengths)}")
ratio = max(lengths) / cs * 100
print(f"  Max/Config ratio:      {ratio:.1f}%")
if max(lengths) <= cs:
    print(f"  => All chunks fit within chunk_size ({max(lengths)} <= {cs})")
else:
    print(f"  => WARNING: {len(exceeding)} chunks EXCEED chunk_size")
    print(f"     MarkdownHeaderTextSplitter splits by headers first, so chunks")
    print(f"     can be shorter than chunk_size if header sections are short.")
    print(f"     But if chunks exceed chunk_size, RecursiveCharacterTextSplitter")
    print(f"     should have split them — possible stale data.")
print()
print(f"  Expected total chunks (269 per AGENTS.md): {269}")
print(f"  Actual total chunks: {total_chunks}")
if total_chunks == 269:
    print(f"  => MATCH: collection matches expected count")
elif total_chunks == 518:
    print(f"  => MISMATCH: old collection (518 chunks = chunk_size=1000 era)")
else:
    print(f"  => DIFFERENT count: {total_chunks} (neither 269 nor 518)")
