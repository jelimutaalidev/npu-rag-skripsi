"""Direct retrieval demo: query ChromaDB without LangGraph agent. READ-ONLY."""
import os, sys, json

os.environ["LANGCHAIN_TRACING_V2"] = "false"
os.environ["LANGSMITH_TRACING"] = "false"

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(SCRIPT_DIR)
sys.path.insert(0, SCRIPT_DIR)

from dotenv import load_dotenv
load_dotenv()

# 1. Load eval question idx 5 (0-indexed line number, no "idx" field in file)
TARGET_IDX = 5
with open("data/eval/eval_questions.jsonl", "r", encoding="utf-8") as f:
    lines = f.readlines()
q = json.loads(lines[TARGET_IDX])
query = q["question"]
ground_truth = q.get("ground_truth", "")

print(f"Query: {query}")
print(f"Ground truth length: {len(ground_truth)} chars")
print()

# 2. Load ChromaDB directly (pure chromadb, no embedding init timeout)
import chromadb

CHROMA_DIR = os.path.join(SCRIPT_DIR, "data", "chroma_db")
COLLECTION = "npu_handbook"

client = chromadb.PersistentClient(path=CHROMA_DIR)
col = client.get_collection(name=COLLECTION)

# 3. Get embedding function info
print(f"Collection count: {col.count()}")
print(f"Collection metadata: {col.metadata}")

# ChromaDB default distance metric is L2 (squared L2).
# To get cosine similarity, we need to use query with results.
# Let's check what distance metric is used by querying and looking at distances.
# Actually, for a proper similarity query we need embeddings.
# Let's use langchain's embedding function.

from langchain_huggingface import HuggingFaceEndpointEmbeddings

embeddings = HuggingFaceEndpointEmbeddings(
    model="BAAI/bge-m3",
    huggingfacehub_api_token=os.getenv("HF_TOKEN"),
)

# Embed the query
query_embedding = embeddings.embed_query(query)

# Query with embedding directly
results = col.query(
    query_embeddings=[query_embedding],
    n_results=3,
    include=["documents", "metadatas", "distances"],
)

# 4. Format output
output = {
    "query": query,
    "ground_truth_excerpt": ground_truth[:500] + "..." if len(ground_truth) > 500 else ground_truth,
    "distance_metric": "L2 (squared Euclidean) — ChromaDB default",
    "notes": "Lower distance = more similar. ChromaDB uses L2 by default; distances are squared L2.",
    "results": []
}

for i in range(3):
    doc = results["documents"][0][i]
    meta = results["metadatas"][0][i] or {}
    dist = results["distances"][0][i]

    output["results"].append({
        "rank": i + 1,
        "distance_l2": round(dist, 6),
        "header_1": meta.get("Header 1", "N/A"),
        "header_2": meta.get("Header 2", "N/A"),
        "content": doc,
    })

# 5. Print summary
print("=" * 60)
print("RETRIEVAL RESULTS (k=3, direct to ChromaDB)")
print("=" * 60)
for r in output["results"]:
    print(f"\n--- Rank {r['rank']} ---")
    print(f"Distance (L2): {r['distance_l2']}")
    print(f"Header 1: {r['header_1']}")
    print(f"Header 2: {r['header_2']}")
    print(f"Content length: {len(r['content'])} chars")
    print(f"Content preview: {r['content'][:200]}...")

# 6. Save to file
out_path = os.path.join(SCRIPT_DIR, "data", "results", "retrieval_example.json")
os.makedirs(os.path.dirname(out_path), exist_ok=True)
with open(out_path, "w", encoding="utf-8") as f:
    json.dump(output, f, indent=2, ensure_ascii=False)

print(f"\nSaved to: {out_path}")
