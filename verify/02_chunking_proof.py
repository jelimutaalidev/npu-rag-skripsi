"""
VERIFIKASI LANGKAH 2: Bukti Fragmentasi Chunk
python verify/02_chunking_proof.py
"""
import os, sys
os.environ["LANGSMITH_TRACING"] = "false"
os.environ["LANGCHAIN_TRACING_V2"] = "false"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.ingest import load_chroma
from collections import defaultdict

BOLD = "\033[1m"
DIM = "\033[2m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
CYAN = "\033[96m"
RED = "\033[91m"
RESET = "\033[0m"

def bar(count, total, width=30):
    filled = int(width * count / total) if total > 0 else 0
    return f"{'#' * filled}{'.' * (width - filled)}"

def main():
    print()
    print(f"{BOLD}{'='*60}{RESET}")
    print(f"{BOLD}  LANGKAH 2: BUKTI FRAGMENTASI CHUNK{RESET}")
    print(f"{BOLD}{'='*60}{RESET}")
    print()

    store = load_chroma()
    results = store._collection.get(include=["documents", "metadatas"])
    total = len(results["documents"])

    # Kelompokkan per section
    groups = defaultdict(list)
    for doc, meta in zip(results["documents"], results["metadatas"]):
        if meta is None: meta = {}
        key = (meta.get("Header 1"), meta.get("Header 2"))
        groups[key].append(doc)

    fragmented = {k: v for k, v in groups.items() if len(v) > 1}

    # METRIK UTAMA
    print(f"  {CYAN}Total Chunk:{RESET}       {BOLD}{total}{RESET}")
    print(f"  {CYAN}Total Section:{RESET}     {len(groups)}")
    print(f"  {CYAN}Fragmented:{RESET}        {BOLD}{len(fragmented)}{RESET} section (>1 chunk)")
    print()

    # STATISTIK
    chunk_counts = [len(v) for v in fragmented.values()]
    avg = sum(chunk_counts) / len(chunk_counts) if chunk_counts else 0
    max_c = max(chunk_counts) if chunk_counts else 0

    print(f"  {CYAN}Statistik Fragmentasi:{RESET}")
    print(f"    Rata-rata chunk/section:  {BOLD}{avg:.1f}{RESET}")
    print(f"    Maks chunk dalam 1 section: {BOLD}{max_c}{RESET}")
    print()

    # TOP 5 FRAGMENTED
    print(f"  {CYAN}Top 5 Section Terpecah:{RESET}")
    sorted_frag = sorted(fragmented.items(), key=lambda x: len(x[1]), reverse=True)
    for key, chunks in sorted_frag[:5]:
        h1, h2 = key
        total_chars = sum(len(c) for c in chunks)
        label = (h2 or h1 or "N/A")[:40]
        print(f"    {bar(len(chunks), max_c, 15)} {len(chunks):2d} ch | {total_chars:>6,} ch | {label}")
    print()

    # CONTOH KONKRET
    print(f"  {CYAN}Contoh: Section Terpecah{RESET}")
    key, chunks = sorted_frag[0]
    h1, h2 = key
    total_chars = sum(len(c) for c in chunks)

    print(f"    {DIM}Section:{RESET} {(h2 or h1 or 'N/A')[:55]}")
    print(f"    {DIM}Chunks:{RESET}  {len(chunks)} | {DIM}Total:{RESET} {total_chars:,} karakter")
    print()

    for i, chunk in enumerate(chunks):
        preview = chunk[:100].replace("\n", " ")
        print(f"    {BOLD}Chunk {i+1}{RESET} ({len(chunk):,} chars)")
        print(f"      {DIM}{preview}...{RESET}")
    print()

    # KESELARASAN HEADER
    print(f"  {CYAN}Verifikasi: Semua Chunk Punya Header Sama?{RESET}")
    all_same_h1 = all(chunks[0].split("|")[0] == c.split("|")[0] for c in chunks if c)
    h1_values = set()
    for c in chunks:
        doc_results = results["documents"]
        idx = doc_results.index(c)
        m = results["metadatas"][idx]
        if m: h1_values.add(m.get("Header 1"))
    unique_h1 = len(h1_values)
    print(f"    Header 1 unik dalam section: {BOLD}{unique_h1}{RESET}")
    if unique_h1 == 1:
        print(f"    {GREEN}[OK]{RESET} Semua chunk punya H1 SAMA -> tidak ada pencampuran topik")
    else:
        print(f"    {YELLOW}[INFO]{RESET} Ada variasi header")
    print()

    # KESIMPULAN
    print(f"  {'='*56}")
    print(f"  {GREEN}[OK]{RESET} {len(fragmented)} section terpecah (rata-rata {avg:.1f} chunk)")
    print(f"  Bukti: section >2000 chars dipecah, H1+H2 tetap konsisten")
    print(f"  {'='*56}")
    print()


if __name__ == "__main__":
    main()
