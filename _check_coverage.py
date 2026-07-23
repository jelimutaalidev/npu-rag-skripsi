"""Check keyword coverage in retrieved chunks."""
import json

with open("data/results/retrieval_example.json", "r", encoding="utf-8") as f:
    data = json.load(f)

for r in data["results"]:
    rank = r["rank"]
    content = r["content"]
    h2 = r["header_2"]
    has_8_sertif = "8 sertifikat" in content.lower()
    has_6_kgiat = "6 kegiatan" in content.lower() or "6 partisipasi" in content.lower()
    has_kgiat_ilmiah = "kegiatan ilmiah" in content.lower() or "scientific" in content.lower()
    has_seminar = "seminar" in content.lower()
    has_workshop = "workshop" in content.lower()
    has_audiens = "audiens" in content.lower() or "peserta" in content.lower()
    has_sertif_4 = "4 sertifikat" in content.lower()

    print(f"Rank {rank} — {h2}")
    print(f"  '8 sertifikat': {has_8_sertif}")
    print(f"  '4 sertifikat': {has_sertif_4}")
    print(f"  '6 kegiatan/partisipasi': {has_6_kgiat}")
    print(f"  'kegiatan ilmiah/scientific': {has_kgiat_ilmiah}")
    print(f"  'seminar': {has_seminar}")
    print(f"  'workshop': {has_workshop}")
    print(f"  'audiens/peserta': {has_audiens}")
    print()

# Now search collection for chunks about "kegiatan ilmiah" / "6 partisipasi"
print("=" * 60)
print("SEARCHING for chunks mentioning '6 kegiatan ilmiah' or 'seminar'...")
print("=" * 60)

import chromadb, os
os.environ["LANGCHAIN_TRACING_V2"] = "false"
os.environ["LANGSMITH_TRACING"] = "false"

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CHROMA_DIR = os.path.join(SCRIPT_DIR, "data", "chroma_db")
client = chromadb.PersistentClient(path=CHROMA_DIR)
col = client.get_collection(name="npu_handbook")

all_data = col.get(include=["documents", "metadatas"])
docs = all_data["documents"]
metas = all_data["metadatas"]

for i, (doc, meta) in enumerate(zip(docs, metas)):
    dl = doc.lower() if doc else ""
    if ("6 kegiatan" in dl or "6 partisipasi" in dl or 
        ("seminar" in dl and "workshop" in dl and "audiens" in dl)):
        h1 = meta.get("Header 1", "N/A") if meta else "N/A"
        h2 = meta.get("Header 2", "N/A") if meta else "N/A"
        print(f"Chunk idx={i}, len={len(doc)}")
        print(f"  H1: {h1}")
        print(f"  H2: {h2}")
        print(f"  Preview: {doc[:300]}...")
        print()
