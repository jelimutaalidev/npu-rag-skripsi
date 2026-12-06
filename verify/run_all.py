"""
RUN ALL: Jalankan Semua Verifikasi
python verify/run_all.py
"""
import os, subprocess, sys

BOLD = "\033[1m"
GREEN = "\033[92m"
RED = "\033[91m"
RESET = "\033[0m"

VERIFY_DIR = os.path.dirname(os.path.abspath(__file__))

SCRIPTS = [
    ("01_header_extraction.py", "Langkah 1: Header Extraction"),
    ("02_chunking_proof.py", "Langkah 2: Chunking Proof"),
    ("03_retrieval_check.py", "Langkah 3: Retrieval k=3"),
    ("04_chunk_statistics.py", "Statistik Panjang Chunk"),
    ("05_baseline_kkn.py", "Baseline Kueri KKN"),
]

def main():
    print()
    print(f"{BOLD}{'='*60}{RESET}")
    print(f"{BOLD}  VERIFICATION PIPELINE - RUN ALL{RESET}")
    print(f"{BOLD}{'='*60}{RESET}")
    print()

    results = []
    for script, desc in SCRIPTS:
        script_path = os.path.join(VERIFY_DIR, script)
        result = subprocess.run(
            [sys.executable, script_path],
            capture_output=False,
            text=True,
        )
        status = "OK" if result.returncode == 0 else "FAIL"
        results.append((desc, status))

    # RINGKASAN
    print(f"{BOLD}{'='*60}{RESET}")
    print(f"{BOLD}  RINGKASAN{RESET}")
    print(f"{BOLD}{'='*60}{RESET}")
    for desc, status in results:
        icon = f"{GREEN}[OK]{RESET}" if status == "OK" else f"{RED}[FAIL]{RESET}"
        print(f"    {icon} {desc}")
    print(f"{BOLD}{'='*60}{RESET}")
    print()


if __name__ == "__main__":
    main()
