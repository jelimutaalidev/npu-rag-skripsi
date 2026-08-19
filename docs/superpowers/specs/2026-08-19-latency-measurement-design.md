# Design — Pengukuran Latency Evaluasi (Baseline vs Agentic)

Tanggal: 2026-08-19
Status: Disetujui (brainstorming)

## Latar Belakang

Revisi sidang: penguji meminta uji latency pada kedua sistem — Conventional RAG
(baseline) dan Agentic self-correcting RAG. Data latency saat ini TIDAK ada di
project:

- `_full_eval_final.py` menghitung `elapsed` (baseline:306-312, agentic:353-356)
  tapi hanya untuk console print, tidak disimpan ke record.
- Timer lama diukur di luar `tpd_retry_call` — mencakup sleep rate-limit/retry
  yang bisa sangat besar.
- `results_FINAL.json` tidak punya field latency; `config.timestamp` hanya
  tanggal run eval.
- Demo server (`stream_server.py:226-231`, `:278`) punya field `duration` dan
  `total_duration` tetapi hardcoded `0`.

## Tujuan

- Tabel latency end-to-end per idx (9 idx) untuk baseline vs agentic.
- Angka `seconds` = waktu eksekusi murni (tidak termasuk sleep retry/rate-limit).
- 1x run per idx (bisa ditambah 3x untuk median nanti jika penguji minta).
- Menjawab "kenapa agentic lebih lambat" secara implisit lewat `iterations`.

## Keputusan Kunci

| Keputusan | Pilihan | Alasan |
|---|---|---|
| Metode | Script terpisah `_measure_latency.py` | Tidak menimpa `results_FINAL.json` |
| Definisi latency | Murni eksekusi (timer reset antar retry) | Konsisten dgn literatur latency RAG |
| Runs per idx | 1x | Cepat; bisa ditambah 3x nanti |
| Breakdown | Total end-to-end saja | Fokus data inti dulu |
| Output | `data/results/latency_results.json` (file baru) | File eksperimen lama aman |

## Arsitektur

Satu file script `_measure_latency.py` di root worktree, meniru pola
`_full_eval_final.py`:

- `LANGSMITH_TRACING=false` + `LANGCHAIN_TRACING_V2=false` sebelum import LangChain.
- `load_dotenv` dari `.env`, `sys.path.insert` untuk resolusi worktree.
- `setup_pipeline_components()` → `(llm, retriever)`, lalu
  `agent_fn = build_agentic_rag(retriever, llm)` — komponen yang SAMA persis
  dengan eval.
- `src/` TIDAK disentuh — hanya dipanggil.

Data flow:
`load_eval_dataset()` (9 idx) → loop per idx → ukur baseline → ukur agentic →
checkpoint (`atomic_write`) → tulis ringkasan di akhir.

## Pengukuran (inti)

```python
# baseline — panggilan langsung, TANPA wrapper retry
t0 = time.perf_counter()
out = conventional_rag(q, retriever, llm)
baseline_seconds = time.perf_counter() - t0

# agentic
t0 = time.perf_counter()
out = agent_fn(q)
agentic_seconds = time.perf_counter() - t0
```

Rate-limit/error: jika panggilan gagal (429/timeout/network), script tidur lalu
mengulang pengukuran dari awal dengan timer di-reset. `seconds` selalu murni satu
run yang sukses. Jumlah percobaan ulang dicatat di field `retries`.

Retry policy (meniru `tpd_retry_call` di `_full_eval_final.py:184-219`):
- `MAX_RETRIES = 15` attempt per panggilan.
- Wait: parse `in XmY.Ys` dari pesan error rate-limit Groq (X*60 + Y + 5 s);
  fallback exponential backoff `min(30 * 2^attempt, 300)` detik.
- Error non-transient (bukan 429/rate-limit/timeout/connection) langsung
  di-raise tanpa retry.

## Resume & Checkpoint

- Checkpoint per idx: setelah baseline+agentic idx selesai, `latency_results.json`
  ditulis ulang via `atomic_write` (tulis temp lalu rename — tidak pernah korup).
- State terpisah `data/results/latency_results.state` berisi `{done_idxs: [0,1,2]}`.
- Resume otomatis: idx di `done_idxs` di-skip (`SKIP (resume)`).
- CLI:
  - `python _measure_latency.py` → semua idx
  - `python _measure_latency.py --idx 0 3 7` → idx tertentu saja
  - `python _measure_latency.py --reset` → hapus state, mulai dari nol

## Struktur Output `latency_results.json`

```json
{
  "config": {
    "timestamp": "...",
    "retriever_k": 3,
    "llm": "openai/gpt-oss-120b",
    "runs_per_idx": 1,
    "dataset": "data/eval/eval_questions.jsonl (9 questions)"
  },
  "results": [
    {
      "idx": 0,
      "question": "...",
      "baseline": {
        "seconds": 3.2,
        "retries": 0,
        "answer": "...",
        "contexts": [...],
        "sources": [...],
        "kw_missing": []
      },
      "agentic": {
        "seconds": 12.8,
        "retries": 1,
        "iterations": 2,
        "answer": "...",
        "contexts": [...],
        "sources": [...],
        "previous_queries": [...],
        "sub_questions": [...],
        "sub_answers": [...],
        "kw_missing": []
      }
    }
  ],
  "summary": {
    "baseline_avg_seconds": 4.1,
    "agentic_avg_seconds": 15.6,
    "ratio_agentic_vs_baseline": 3.8,
    "valid_count": 9,
    "failed_count": 0
  }
}
```

Field `ragas` sengaja tidak ada — scoring tidak diulang; sudah ada di
`results_FINAL.json`. Setiap `seconds` selalu berdampingan dengan
`answer`/`contexts`/`iterations` dari run yang sama persis, sehingga angka bisa
diverifikasi.

## Error Handling

- Gagal setelah MAX_RETRIES → entri dicatat dengan `"seconds": null` dan
  `"answer": "[PIPELINE ERROR] ..."`, idx ditandai TIDAK selesai di state
  → resume mencoba lagi.
- `summary` hanya menghitung dari idx yang punya `seconds` valid (null dilewati,
  jumlahnya dicatat).
- `kw_missing` dihitung dengan `check_complete` yang sama seperti eval
  (format konsisten).

## Testing

File `tests/test_measure_latency.py`, meniru pola `test_full_eval_final.py`
(MagicMock, tanpa API key):

1. Baseline: mock `conventional_rag` → assert `seconds > 0` dan struktur record
   lengkap (answer, contexts, sources, kw_missing).
2. Agentic: mock `agent_fn` → assert `seconds`, `iterations`, `previous_queries`.
3. Retry reset timer: mock gagal 1x (raise `httpx.ConnectError`) lalu sukses →
   assert `seconds` tidak termasuk waktu sleep retry, `retries == 1`.
4. Resume: state `done_idxs=[0,1]` → assert idx 0,1 di-skip, idx 2 diukur.
5. Checkpoint: simulasikan 2 idx selesai → `latency_results.json` berisi data
   valid.
6. Tidak menyentuh file lain: assert `results_FINAL.json` tidak berubah setelah
   run pengukuran.

### Edge Cases yang Diuji

- **Empty dataset** → results kosong, summary kosong, tidak error.
- **Semua idx gagal** → semua `seconds: null`, summary kosong + catatan
  `failed_count`, tidak error.
- **Sebagian gagal** → summary hanya dari yang valid, `failed_count` dicatat.
- **Resume dengan state kosong / file state hilang** → mulai dari nol tanpa error.
- **Resume dengan `--idx` yang sudah selesai** → di-skip (tidak diukur ulang).
- **`--idx` di luar range (mis. 99)** → warning dan diabaikan.
- **`--reset`** → state dihapus, file hasil dibiarkan (user yang hapus manual),
  run berikutnya dari nol.
- **Timer mulai dari nol saat retry** → tidak ada waktu sleep yang bocor ke
  `seconds` (monotonic: pakai `time.perf_counter`).
- **Output atomik korup di tengah** → `atomic_write` pakai temp+rename; file
  final hanya berisi JSON valid.
- **Callback retry menghabiskan semua attempt** → error akhir ditulis ke entri,
  idx tidak ditandai done, resume akan mencoba lagi.
- **Summary dengan mix valid+failed** → `valid_count` = jumlah idx dengan
  `seconds` valid, `failed_count` = sisanya; average hanya dari yang valid.
- **Prompt/komponen setup gagal** → exit non-zero dengan pesan jelas, state
  tidak diubah.
- **Double-run tanpa `--reset`** → semua idx sudah done, tidak ada pemanggilan
  API, pesan "sudah lengkap".
- **Hasil baseline/agentic punya key tidak standar** → record dibangun dari
  field yang ada, missing key diisi default (defensive get).

## File yang Terlibat

- **Baru**: `_measure_latency.py` (script utama)
- **Baru**: `tests/test_measure_latency.py`
- **Baru (runtime)**: `data/results/latency_results.json`,
  `data/results/latency_results.state`
- **Dibaca saja**: `src/evaluate.py` (setup_pipeline_components),
  `src/conventional_rag.py`, `src/agentic_rag.py`, `data/eval/eval_questions.jsonl`

## Non-Goals

- Tidak mengubah `src/agentic_rag.py` / `src/conventional_rag.py` (bukti
  eksperimen).
- Tidak menyentuh `results_FINAL.json`, `results_FINAL_phase1.json`,
  `phase2_state.json`.
- Tidak menghitung ulang RAGAS.
- Tidak mengukur demo server (ditunda; bisa jadi fase berikutnya jika penguji
  minta latency demo).
- Tidak menambah breakdown per node (bisa jadi fase berikutnya).