# NPU RAG Skripsi

Self-correcting RAG for Buku Pedoman Akademik Universitas Nusa Putra.
Conventional RAG (baseline) + LangGraph agentic RAG, evaluated via RAGAS (5 metrics).

## Active Worktree

All dev and eval happens in the worktree:
```
cd .worktrees/fix-grade-sub-questions
```

Python env: `D:\Jeli\myenv\Scripts\python.exe` (not `venv/`). Confirmed: pytest 9.1.1, fastapi 0.141.1, chromadb 1.5.9, langchain 1.3.14, groq 0.37.1.

## Chunking & Retrieval

- ChromaDB: collection `npu_handbook`, 269 chunks, H1+H2 only (no H3), `chunk_size=2000`, `overlap=200`, retriever `k=3`
- Embeddings: `BAAI/bge-m3` via HF Inference API (`HF_TOKEN` req., no local download)
- LLM: Groq `openai/gpt-oss-120b`
- RAGAS evaluator: Gemini via LiteLLM (`get_ragas_llm`)

## Eval Dataset

- 9 questions in `data/eval/eval_questions.jsonl` (idx 0..8), category S1/S2/S3
- S1={0,1,2} single-hop, S2={3,4,5} multi-hop intra-section, S3={6,7,8} multi-hop cross-section
- Majority vote (3x runs) for idx 2, 6

## Eval Pipeline (two-phase)

```bash
cd .worktrees/fix-grade-sub-questions
python _full_eval_final.py              # Phase 1 + 2
python _full_eval_final.py --phase 1    # Pipeline only
python _full_eval_final.py --phase 2    # RAGAS scoring only (resume)
```

Phase 1 checkpoint: `results_FINAL_phase1.json` (per-idx). Phase 2: `phase2_state.json` (per-question).
Final: `data/results/results_FINAL.json`.

## Agentic Graph (v3)

7 nodes: `decompose_question → generate_query → retrieve → collect_contexts → grade_sub_questions → synthesize_answer` (or `rewrite_query` loop, max 5 iter). Uses `Command` routing with `all_found` logic.

## Demo: React + Python Backend

**Backend** — `demo/stream_server.py` in worktree (port 8767):
```bash
cd .worktrees/fix-grade-sub-questions
python demo/stream_server.py            # FastAPI + SSE at :8767
```
Has worktree path resolution (`_SCRIPT_DIR`/`_PROJECT_ROOT`/`sys.path.insert`). Node_start timing fix applied (synthesize_answer fires before first token).

**Frontend** — React app at `D:\Jeli\demo-self-correcting/`:
```bash
cd D:\Jeli\demo-self-correcting
npm run dev                             # Vite dev server at :3000
```

### Demo Replay Layer (agentic output deterministik)

Root cause demo-vs-eksperimen (idx 7): LLM Groq non-determinisme di `generate_query`/`grade_sub_questions`. Fix: pertanyaan yang **exact-match** `data/results/results_FINAL.json` di-replay dari hasil terekam (deterministik); pertanyaan bebas tetap live. Hanya di `demo/stream_server.py` — `src/` TIDAK disentuh.

- `demo/replay.py` — `load_recorded`, `find_recorded`, `build_chunk_index` (ChromaDB content→headers), `build_raw_chunks`, `build_final_state`, `build_replay_events`
- Flow `_run_sync_stream`: replay branch diambil SEBELUM baseline.
- Tes: `tests/test_demo_replay.py` (19 tests, semua PASS).

## Latency Measurement (revisi sidang)

```bash
cd .worktrees/fix-grade-sub-questions
python _measure_latency.py              # semua idx, resume otomatis
python _measure_latency.py --idx 0 3 7  # idx tertentu
python _measure_latency.py --reset      # mulai dari nol
```

- Output: `data/results/latency_results.json` (baru, TIDAK menyentuh `results_FINAL.json`)
- `seconds` = waktu eksekusi murni (timer `perf_counter`, reset antar retry; exclude sleep rate-limit)
- Checkpoint per idx via `atomic_write`; resume otomatis dari `latency_results.state`
- Tes: `pytest tests/test_measure_latency.py -v`

## Playwright MCP Testing

```bash
npx @playwright/mcp@latest --port 8931  # Start server
```
Test script: `demo/test-via-mcp.mjs` in the worktree (connects to MCP at 8931, navigates to `http://localhost:3000`). Run it while backend + frontend + MCP are all up. Older scripts (`demo-validate-*.mjs` under `C:\Users\jey\...`) are from a different machine and not present here.

## Question Ranking (for Demo)

Dropdown sorted by agentic performance (best first). Default = idx 7 (SCP alih jenjang D3→S1, Correctness 0.956).

| Rank | Idx | Label | Correctness |
|------|-----|-------|:-----------:|
| 1 | 7 | SCP alih jenjang D3→S1 | **0.956** |
| 2 | 0 | Divisi CDU (kurikulum 5 tahun) | 0.920 |
| 3 | 1 | IPK min 2,85 mahasiswa asing | 0.911 |
| 4 | 8 | SKS min + Syarat Skripsi Internasional | 0.836 |
| 5 | 5 | 8 sertifikat + 6 kegiatan ilmiah | 0.796 |
| 6 | 4 | Grade lulus + target 4 LO | 0.723 |
| 7 | 3 | Cuti akademik maksimal | 0.716 |
| 8 | 6 | KKN: birokrasi lokal vs asing | 0.669 |
| 9 | 2 | 3 tipe kelas perkuliahan | 0.439 |

Labels defined in `mockBackend.ts:questionLabels`; full questions and rankings in `data/eval/eval_questions.jsonl`.

## Defense / Temuan Docs

- `docs/temuan-query-custom-syarat-sidang.md` — analisis query bebas ("syarat ikut sidang"): baseline k=3 gagal (chunk 2.9.2.5 deskriptif tanpa angka, LLM menjawab "tidak menemukan"), agentic decompose+rewrite berhasil; semua klaim terverifikasi. Insight sidang: "Saya tidak menemukan informasi..." = respons LLM asli (bukan mock) karena retrieval baseline gagal.
- `docs/analisis-perbandingan-baseline-vs-agentic.md` — perbandingan kualitatif.
- `verify/` — skrip verifikasi bukti + dokumen bab 4 (REKAP-DISCREPANCY, CHEAT-SHEET-SIDANG, dll).

## Critical Setup Quirks

- `LANGSMITH_TRACING=false` and `LANGCHAIN_TRACING_V2=false` must be set **before any LangChain import**. Every runnable script sets this at the very top.
- `data/results/` and `data/chroma_db/` are gitignored.
- RAGAS evaluator uses `llama-3.3-70b-versatile` for `json_schema` structured output (only Groq 70b supports this).

## Testing

```bash
cd .worktrees/fix-grade-sub-questions
pytest tests/test_full_eval_final.py -v   # 67 tests, MagicMock (no API keys needed)
pytest tests/test_demo_replay.py -v      # 19 tests, replay layer (no API keys needed)
pytest tests/test_measure_latency.py -v  # 34 tests, latency CLI (no API keys needed)
```

Run bersamaan: `pytest tests/test_full_eval_final.py tests/test_demo_replay.py tests/test_measure_latency.py -q` → 120 PASS.

Quirks:
- `pytest tests/` (full suite) **HANG** — plugin langsmith tanpa pytest-timeout. Selalu jalankan daftar file target, bukan seluruh folder.
- `tests/test_agentic_rag.py::test_rewrite_prompt_includes_placeholders` **gagal (pre-existing)** — assert `{unanswered_info}` di REWRITE_PROMPT v3 yang sudah tidak ada. JANGAN di-"perbaiki": `src/agentic_rag.py` adalah bukti eksperimen dan tidak boleh diubah.
- Integration tests di root `tests/` require API keys. Use `pytest -m "not integration"` to skip.

## Charts from Latest Data

```bash
cd .worktrees/fix-grade-sub-questions
python tests/generate_all_charts.py      # 3 charts in figures/
```
