"""
VERIFIKASI: Baseline Kueri KKN (idx 6)
python verify/05_baseline_kkn.py
"""
import os, sys, json, io
os.environ["LANGSMITH_TRACING"] = "false"
os.environ["LANGCHAIN_TRACING_V2"] = "false"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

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
    # Cari file
    possible = [
        "data/results/results_FINAL.json",
        "results_FINAL.json",
    ]
    data_path = None
    for p in possible:
        if os.path.exists(p):
            data_path = p
            break

    if not data_path:
        print(f"  {RED}[ERROR]{RESET} results_FINAL.json tidak ditemukan")
        return

    with open(data_path, encoding="utf-8") as f:
        data = json.load(f)

    idx = 6
    item = data["baseline"]["questions"][idx]

    print()
    print(f"{BOLD}{'='*60}{RESET}")
    print(f"{BOLD}  VERIFIKASI: BASELINE KUERI KKN (idx 6){RESET}")
    print(f"{BOLD}{'='*60}{RESET}")
    print()

    # PERTANYAAN
    print(f"  {CYAN}Pertanyaan:{RESET}")
    q = item["question"]
    print(f"    {BOLD}{q[:70]}{RESET}")
    if len(q) > 70:
        print(f"    {q[70:]}")
    print()

    # KONTEKS
    print(f"  {CYAN}Konteks Diambil (Top-K=3):{RESET}")
    for i, ctx in enumerate(item["contexts"], 1):
        preview = ctx[:120].replace("\n", " ")
        print(f"    {BOLD}Ctx{i}{RESET} ({len(ctx):,} ch) {DIM}{preview}...{RESET}")
    print()

    # HITUNGAN KATA KUNCI
    all_ctx = " ".join(item["contexts"]).lower()
    lokal = all_ctx.count("lokal")
    reguler = all_ctx.count("reguler")
    asing = all_ctx.count("asing")
    total_kata = lokal + reguler + asing

    print(f"  {CYAN}Analisis Kata Kunci:{RESET}")
    if total_kata > 0:
        print(f"    'lokal'   {bar(lokal, total_kata, 20)} {lokal:2d} ({lokal/total_kata*100:.0f}%)")
        print(f"    'reguler' {bar(reguler, total_kata, 20)} {reguler:2d} ({reguler/total_kata*100:.0f}%)")
        print(f"    'asing'   {bar(asing, total_kata, 20)} {asing:2d} ({asing/total_kata*100:.0f}%)")
    print()

    # GROUND TRUTH VS JAWABAN
    print(f"  {CYAN}Ground Truth:{RESET}")
    gt = item["ground_truth"]
    print(f"    {DIM}{gt[:100]}...{RESET}")
    print()

    # KESIMPULAN
    print(f"  {'='*56}")
    if asing > lokal + reguler:
        print(f"  {GREEN}[BENAR]{RESET} Klaim skripsi terbenarkan")
        print(f"  'asing' ({asing}) mendominasi 'lokal' ({lokal}) + 'reguler' ({reguler})")
        print(f"  Baseline gagal mengidentifikasi prosedur lokal")
    else:
        print(f"  {YELLOW}[CEK ULANG]{RESET} Dominasi 'asing' tidak cukup jelas")
    print(f"  {'='*56}")
    print()


if __name__ == "__main__":
    main()
