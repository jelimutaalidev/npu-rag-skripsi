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

# Find chunks with H1 containing "2.1.5" or "Lecturer"
print("=== Searching for chunks matching thesis claim ===")
print("Target: H1: 2.1.5 Lecturer → H2: 2.1.6 Coordinating Lecture")
print()

found = False
for i, (doc_id, meta, content) in enumerate(zip(docs['ids'], docs['metadatas'], docs['documents'])):
    if meta is None:
        continue
    h1 = meta.get('Header 1', '')
    h2 = meta.get('Header 2', '')
    
    if '2.1.5' in h1 or 'LECTURER' in h1.upper():
        print(f"Chunk idx={i}")
        print(f"ID: {doc_id}")
        print(f"H1: {h1}")
        print(f"H2: {h2}")
        print(f"Content length: {len(content)} chars")
        print(f"Content preview:\n{content[:500]}")
        print("-" * 80)
        found = True

if not found:
    print("No chunks found with H1 containing '2.1.5' or 'LECTURER'")
    print("\nListing all H1 headers:")
    h1_set = set()
    for meta in docs['metadatas']:
        if meta and 'Header 1' in meta:
            h1_set.add(meta['Header 1'])
    for h in sorted(h1_set):
        print(f"  - {h}")
