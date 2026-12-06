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

print("=== VERIFIKASI FAKTUAL DATA ===\n")

# 1. Total chunks
print(f"1. Total chunks: {len(docs['ids'])}")

# 2. Content length stats
content_lengths = [len(d) for d in docs['documents']]
print(f"2. Rata-rata: {sum(content_lengths)//len(content_lengths)} karakter")
print(f"   Min: {min(content_lengths)} karakter")
print(f"   Max: {max(content_lengths)} karakter")

# 3. Check chunk #042 (idx=34)
print("\n3. CHUNK #042 (idx=34):")
chunk = docs['documents'][34]
meta = docs['metadatas'][34]
print(f"   ID: {docs['ids'][34]}")
print(f"   Metadata: {meta}")
print(f"   Ukuran: {len(chunk)} karakter")
print(f"\n   Isi lengkap:")
print(f"   {chunk}")

# 4. Check bilingual claim
print("\n4. VERIFIKASI BILINGUAL:")
if "|" in chunk:
    parts = chunk.split("|")
    print(f"   Ditemukan separator '|' sebanyak {len(parts)-1} kali")
    print(f"   -> Chunk mengandung teks dwibahasa (Indonesia | English)")
else:
    print("   TIDAK ditemukan separator '|' -> Bukan bilingual!")

# 5. Check other chunks for bilingual
print("\n5. CEK BILINGUAL PADA CHUNK LAIN:")
bilingual_count = 0
for i, doc in enumerate(docs['documents']):
    if "|" in doc:
        bilingual_count += 1
print(f"   Chunk dengan '|' (bilingual): {bilingual_count} dari {len(docs['documents'])}")
print(f"   Persentase: {bilingual_count*100//len(docs['documents'])}%")
