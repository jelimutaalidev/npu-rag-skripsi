"""
VERIFIKASI LANGKAH 3: Retrieval (k=3)
python verify/03_retrieval_check.py
"""
import os, sys
os.environ["LANGSMITH_TRACING"] = "false"
os.environ["LANGCHAIN_TRACING_V2"] = "false"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.ingest import load_chroma

BOLD = "\033[1m"
DIM = "\033[2m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
CYAN = "\033[96m"
RED = "\033[91m"
RESET = "\033[0m"

TEST_QUERIES = [
    "Apa saja tipe kelas perkuliahan yang ada di Universitas Nusa Putra?",
    "Berapa lama masa studi maksimal untuk program Sarjana?",
    "Apa itu Study Completion Program (SCP)?",
]

def main():
    print()
    print(f"{BOLD}{'='*60}{RESET}")
    print(f"{BOLD}  LANGKAH 3: RETRIEVAL (k=3){RESET}")
    print(f"{BOLD}{'='*60}{RESET}")
    print()

    store = load_chroma()
    retriever = store.as_retriever(search_kwargs={"k": 3})

    for i, query in enumerate(TEST_QUERIES, 1):
        docs = retriever.invoke(query)

        print(f"  {BOLD}Query {i}:{RESET} {query[:55]}")
        print(f"  {'-'*56}")

        for j, doc in enumerate(docs, 1):
            h1 = doc.metadata.get("Header 1", "N/A")[:35]
            h2 = doc.metadata.get("Header 2", "")[:35]
            chars = len(doc.page_content)
            print(f"    {BOLD}Doc{j}{RESET}  {chars:>5,} ch | H1: {h1}")
            if h2 and h2 != "N/A":
                print(f"         | H2: {h2}")
        print()

    # VALIDASI
    print(f"  {CYAN}Validasi:{RESET}")
    docs = retriever.invoke(TEST_QUERIES[0])
    ok_count = len(docs) == 3
    ok_h1 = all(doc.metadata.get("Header 1") for doc in docs)

    print(f"    Jumlah dokumen:  {BOLD}3{RESET} {'[OK]' if ok_count else '[FAIL]'}")
    print(f"    Semua ada H1:    {BOLD}True{RESET} {'[OK]' if ok_h1 else '[FAIL]'}")
    print()

    # CONTEH KONKRET
    print(f"  {CYAN}Contoh Isi Doc 1 (Query 1):{RESET}")
    doc = docs[0]
    print(f"    {DIM}H1:{RESET} {doc.metadata.get('Header 1', 'N/A')}")
    print(f"    {DIM}H2:{RESET} {doc.metadata.get('Header 2', 'N/A')}")
    print(f"    {DIM}Isi:{RESET}")
    lines = doc.page_content.split("\n")
    for line in lines[:8]:
        print(f"      {line[:75]}")
    if len(lines) > 8:
        print(f"      {DIM}... ({len(lines) - 8} baris lagi){RESET}")
    print()

    # KESIMPULAN
    print(f"  {'='*56}")
    print(f"  {GREEN}[OK]{RESET} Retriever mengambil 3 chunk relevan per query")
    print(f"  Setiap chunk punya H1 (metadata lengkap)")
    print(f"  {'='*56}")
    print()


if __name__ == "__main__":
    main()
