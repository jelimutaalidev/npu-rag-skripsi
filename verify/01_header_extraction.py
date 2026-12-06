"""
VERIFIKASI LANGKAH 1: Ekstraksi Header (H1 + H2)
python verify/01_header_extraction.py
"""
import os, sys
os.environ["LANGSMITH_TRACING"] = "false"
os.environ["LANGCHAIN_TRACING_V2"] = "false"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.ingest import load_chroma
from collections import Counter

# ANSI colors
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
    print(f"{BOLD}  LANGKAH 1: EKSTRAKSI HEADER (H1 + H2){RESET}")
    print(f"{BOLD}{'='*60}{RESET}")
    print()

    store = load_chroma()
    results = store._collection.get(include=["documents", "metadatas"])
    total = len(results["documents"])

    # Hitung H1 & H2
    h1_counter = Counter()
    h2_counter = Counter()
    h1_none = h2_none = both = 0

    for meta in results["metadatas"]:
        if meta is None:
            h1_none += 1
            h2_none += 1
            continue
        h1 = meta.get("Header 1")
        h2 = meta.get("Header 2")
        if h1: h1_counter[h1] += 1
        else: h1_none += 1
        if h2: h2_counter[h2] += 1
        else: h2_none += 1
        if h1 and h2: both += 1

    pct_both = (both / total) * 100

    # METRIK UTAMA
    print(f"  {CYAN}Total Chunk:{RESET}  {BOLD}{total}{RESET}")
    print(f"  {CYAN}Header 1:{RESET}     {len(h1_counter)} unik | {h1_none} kosong")
    print(f"  {CYAN}Header 2:{RESET}     {len(h2_counter)} unik | {h2_none} kosong")
    print(f"  {CYAN}H1 + H2:{RESET}      {BOLD}{both}/{total}{RESET} ({pct_both:.1f}%)")
    print()

    # BAR VISUAL
    print(f"  {DIM}Header terisi:{RESET}")
    print(f"    H1  {bar(total - h1_none, total)} {BOLD}{total - h1_none}{RESET}/{total}")
    print(f"    H2  {bar(total - h2_none, total)} {BOLD}{total - h2_none}{RESET}/{total}")
    print()

    # TOP 5 SECTIONS
    print(f"  {CYAN}Top 5 Section:{RESET}")
    for h1, count in h1_counter.most_common(5):
        print(f"    {bar(count, h1_counter.most_common(1)[0][1], 20)} {count:3d}  {h1[:42]}")
    print()

    # CONTEH KONKRET
    print(f"  {CYAN}Contoh 1 Chunk:{RESET}")
    for doc, meta in zip(results["documents"], results["metadatas"]):
        if meta and meta.get("Header 1") and meta.get("Header 2"):
            h1 = meta["Header 1"][:50]
            h2 = meta["Header 2"][:50]
            preview = doc[:120].replace("\n", " ")
            print(f"    {DIM}H1:{RESET} {h1}")
            print(f"    {DIM}H2:{RESET} {h2}")
            print(f"    {DIM}Isi:{RESET} {preview}...")
            break
    print()

    # KESIMPULAN
    print(f"  {'='*56}")
    if pct_both >= 90:
        print(f"  {GREEN}[OK]{RESET} Mayoritas chunk punya H1+H2 -> topik terisolasi")
    elif pct_both >= 70:
        print(f"  {YELLOW}[PARTIAL]{RESET} Sebagian chunk tanpa heading (dari PDF divider)")
    else:
        print(f"  {RED}[FAIL]{RESET} Perlu perbaikan ekstraksi heading")
    print(f"  {'='*56}")
    print()


if __name__ == "__main__":
    main()
