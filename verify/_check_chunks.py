import sys, io, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEndpointEmbeddings
import os
from dotenv import load_dotenv

load_dotenv()

embeddings = HuggingFaceEndpointEmbeddings(
    model="BAAI/bge-m3",
    huggingfacehub_api_token=os.getenv("HF_TOKEN"),
)

vector_store = Chroma(
    collection_name="npu_handbook",
    embedding_function=embeddings,
    persist_directory="data/chroma_db",
)

docs = vector_store.get()
print(f"Total chunks: {len(docs['ids'])}")

# Summary stats
content_lengths = [len(d) for d in docs['documents']]
print(f"Content length: min={min(content_lengths)}, max={max(content_lengths)}, avg={sum(content_lengths)//len(content_lengths)}")

# Header distribution
header_counts = {}
for m in docs['metadatas']:
    if m is None:
        h1 = "No Header"
    else:
        h1 = m.get('Header 1', 'No H1')
    header_counts[h1] = header_counts.get(h1, 0) + 1

print("\nHeader 1 distribution:")
for k, v in sorted(header_counts.items(), key=lambda x: -x[1]):
    print(f"  {k}: {v} chunks")

# Show 1 example
print("\n=== EXAMPLE CHUNK (idx=5) ===")
print(f"ID: {docs['ids'][5]}")
print(f"Metadata: {docs['metadatas'][5]}")
print(f"Content ({len(docs['documents'][5])} chars):")
print(docs['documents'][5][:600])

print("\n=== EXAMPLE CHUNK (idx=50) ===")
print(f"ID: {docs['ids'][50]}")
print(f"Metadata: {docs['metadatas'][50]}")
print(f"Content ({len(docs['documents'][50])} chars):")
print(docs['documents'][50][:600])
