# CLAIMS REFERENCE SHEET
## Peta Klaim Skripsi + Bukti Kode & Data

**Skripsi:** Self-Correcting RAG untuk Buku Pedoman Akademik Universitas Nusa Putra
**Tujuan:** Referensi cepat saat sidang — setiap klaim dilengkapi bukti kode dan data

---

## CARA PAKAI

1. **Dosen tanya klaim X** → Cari di daftar isi
2. **Lihat status** → ✅ BENAR / ⚠️ DISCREPANCY / 🔶 PERLU KLAUSULA
3. **Tunjukkan kode** → Ikuti path file + baris yang tercantum
4. **Tunjukkan data** → Lihat bagian "Bukti Data"

---

## DAFTAR ISI

1. [BAB 4.1: Arsitektur Sistem](#bab-41)
2. [BAB 4.2: Hasil RAGAS](#bab-42)
3. [BAB 4.3: Analisis Kompleksitas](#bab-43)
4. [BAB 4.4: Analisis Metrik](#bab-44)
5. [Quick Reference: Lokasi Kode](#quick-reference)

---

<a id="bab-41"></a>
## BAB 4.1: ARSITEKTUR SISTEM

### 4.1.2 Baseline RAG

---

#### ✅ KLAIM: Pipeline RAG Linier

**Tertulis:** "pipeline RAG linier yang mengeksekusi satu kali pemanggilan retriever"

**Status:** ✅ BENAR

**Bukti Kode:**
```
File: src/conventional_rag.py
Baris: 25
```
```python
docs = retriever.invoke(query)  # Satu pemanggilan retriever
```

**Bukti Data:** Tidak ada (klaim arsitektural)

---

#### ✅ KLAIM: Top-K = 3

**Tertulis:** "parameter Top-K = 3"

**Status:** ✅ BENAR

**Bukti Kode:**
```
File: src/evaluate.py
Baris: 210
```
```python
retriever = vector_store.as_retriever(search_kwargs={"k": 3})
```

**Bukti Data:** Tidak ada (klaim konfigurasi)

---

#### ✅ KLAIM: Tanpa Validasi Relevansi

**Tertulis:** "tanpa mekanisme validasi relevansi dokumen"

**Status:** ✅ BENAR

**Bukti Kode:**
```
File: src/conventional_rag.py
Baris: 25-43 (seluruh fungsi)
```
```python
def conventional_rag(query: str, retriever, llm) -> dict:
    docs = retriever.invoke(query)      # Retrieve
    contexts = [doc.page_content for doc in docs]
    context_text = "\n\n".join(contexts)
    response = llm.invoke(messages)      # Langsung generate
    return {"answer": response.content, "contexts": contexts, "sources": sources}
    # TIDAK ada tahap grading/filtering
```

**Bukti Data:** Tidak ada (klaim arsitektural)

---

#### ✅ KLAIM: Gagal Identifikasi Prosedur Lokal

**Tertulis:** "sistem baseline gagal mengidentifikasi prosedur bagi mahasiswa lokal reguler"

**Status:** ✅ BENAR

**Bukti Kode:** Tidak ada (klaim output)

**Bukti Data:**
```
File: verify/05_baseline_kkn.py (output)
Query: "Perbedaan birokrasi KKN antara mahasiswa lokal dan asing"
Hasil: kata 'asing' muncul 7x, 'lokal' 1x, 'reguler' 0x
```

---

### 4.1.3 Self-Correcting Agent

---

#### ✅ KLAIM: LangGraph Max 5 Iterasi

**Tertulis:** "siklus iteratif yang dibatasi maksimum 5 iterasi"

**Status:** ✅ BENAR

**Bukti Kode:**
```
File: src/agentic_rag.py
Baris: 88
```
```python
MAX_ITERATIONS = 5
```

**Bukti Kode (loop condition):**
```
File: src/agentic_rag.py
Baris: 289-294
```
```python
iteration = state.get("iteration", 0) + 1
target = "generate_query" if iteration < MAX_ITERATIONS else "synthesize_answer"
routing_log.append({
    "from": "rewrite_query",
    "to": target,
    "reason": f"Self-correction iteration {iteration}/{MAX_ITERATIONS}" if iteration < MAX_ITERATIONS else f"Max iterations ({MAX_ITERATIONS}) reached",
    "iteration": iteration,
})
```

**Bukti Data:** Tidak ada (klaim arsitektural)

---

#### ✅ KLAIM: Majority Vote 3x untuk KKN (idx 6)

**Tertulis:** "kueri ini diuji ulang sebanyak tiga kali"

**Status:** ✅ BENAR

**Bukti Kode:** Tidak ada (konfigurasi di results)

**Bukti Data:**
```
File: data/results/results_FINAL.json
Path: config.majority_vote_idxs
Value: [2, 6]
```
```json
{
  "config": {
    "majority_vote_idxs": [2, 6]
  }
}
```

---

#### ✅ KLAIM: Faithfulness 0.25-0.625 (avg 0.425)

**Tertulis:** "skor Faithfulness berkisar antara 0,25 hingga 0,625 (rata-rata 0,425)"

**Status:** ✅ BENAR

**Bukti Data:**
```
File: data/results/results_FINAL.json
Path: agentic.questions[6].ragas.faithfulness
```
```json
{
  "mean": 0.425,
  "std": 0.1887,
  "scores": [0.4, 0.625, 0.25]
}
```

---

#### ✅ KLAIM: Context Recall Sempurna 1.0

**Tertulis:** "Context Recall secara konsisten mencapai skor sempurna (1,0) pada ketiga percobaan"

**Status:** ✅ BENAR

**Bukti Data:**
```
File: data/results/results_FINAL.json
Path: agentic.questions[6].ragas.context_recall
```
```json
{
  "mean": 1.0,
  "std": 0.0,
  "scores": [1.0, 1.0, 1.0]
}
```

---

<a id="bab-42"></a>
## BAB 4.2: HASIL RAGAS

---

#### ✅ KLAIM: Overall Faithfulness +20.82%

**Tertulis:** "Faithfulness ... meningkat sebesar 20,82% (dari 0,7041 menjadi 0,8507)"

**Status:** ✅ BENAR

**Bukti Data:**
```
File: data/results/results_FINAL.json
Path: overall_metrics.faithfulness
```
```
Baseline:  0.7041
Agentic:   0.8507
Peningkatan: +20.82%
```

---

#### ✅ KLAIM: Overall Answer Relevancy +29.86%

**Tertulis:** "Answer Relevancy ... meningkat sebesar 29,86% (dari 0,6684 menjadi 0,8680)"

**Status:** ✅ BENAR

**Bukti Data:**
```
File: data/results/results_FINAL.json
Path: overall_metrics.answer_relevancy
```
```
Baseline:  0.6684
Agentic:   0.8680
Peningkatan: +29.86%
```

---

#### ✅ KLAIM: Overall Context Precision +95.14%

**Tertulis:** "Context Precision ... peningkatan memecahkan rekor sebesar 95,14%"

**Status:** ✅ BENAR

**Bukti Data:**
```
File: data/results/results_FINAL.json
Path: overall_metrics.context_precision
```
```
Baseline:  0.3333
Agentic:   0.6504
Peningkatan: +95.14%
```

---

#### ✅ KLAIM: Overall Context Recall +33.33%

**Tertulis:** "Context Recall ... meningkat signifikan ... (+33,33%)"

**Status:** ✅ BENAR

**Bukti Data:**
```
File: data/results/results_FINAL.json
Path: overall_metrics.context_recall
```
```
Baseline:  0.6667
Agentic:   0.8889
Peningkatan: +33.33%
```

---

<a id="bab-43"></a>
## BAB 4.3: ANALISIS KOMPLEKSITAS

---

#### ✅ KLAIM: S1 Faithfulness 0.7778 → 0.9753

**Tertulis:** "Self-Correcting Agent mencatatkan peningkatan moderat dari 0,7778 menjadi 0,9753"

**Status:** ✅ BENAR

**Bukti Data:**
```
File: data/results/results_FINAL.json

S1 (idx 0,1,2) Faithfulness:
  idx=0: 1.0000 → 1.0000
  idx=1: 1.0000 → 1.0000
  idx=2: 0.3333 → 0.9259 (majority vote)
  
Rata-rata: 0.7778 → 0.9753
```

---

#### ✅ KLAIM: S2 Faithfulness 0.8000 vs 0.7685

**Tertulis:** "kedua arsitektur menunjukkan performa yang sangat kompetitif dengan selisih tipis (Conv 0,8000 vs Agt 0,7685)"

**Status:** ✅ BENAR

**Bukti Data:**
```
File: data/results/results_FINAL.json

S2 (idx 3,4,5) Faithfulness:
  idx=3: 0.5000 → 0.6667
  idx=4: 1.0000 → 0.7500
  idx=5: 0.9000 → 0.8889

Rata-rata: 0.8000 → 0.7685
```

---

#### ✅ KLAIM: S3 Faithfulness 0.5344 → 0.8083

**Tertulis:** "baseline RAG konvensional mengalami penurunan drastis hingga 0,5344, sementara Self-Correcting Agent berhasil meningkatkan rata-rata Faithfulness menjadi 0,8083"

**Status:** ✅ BENAR

**Bukti Data:**
```
File: data/results/results_FINAL.json

S3 (idx 6,7,8) Faithfulness:
  idx=6: 0.1429 → 0.4250 (majority vote)
  idx=7: 0.5714 → 1.0000
  idx=8: 0.8889 → 1.0000

Rata-rata: 0.5344 → 0.8083
```

---

#### ✅ KLAIM: idx 7 Naik 0.5714 → 1.0000

**Tertulis:** "kueri alih jenjang D3 ke S1 (idx 7) yang naik dari 0,5714 menjadi 1,0000"

**Status:** ✅ BENAR

**Bukti Data:**
```
File: data/results/results_FINAL.json
Path: agentic.questions[7].ragas.faithfulness
```
```
Baseline:  0.5714
Agentic:   1.0000
```

---

#### ✅ KLAIM: idx 8 Naik 0.8889 → 1.0000

**Tertulis:** "kueri SKS dan skripsi internasional (idx 8) yang naik dari 0,8889 menjadi 1,0000"

**Status:** ✅ BENAR

**Bukti Data:**
```
File: data/results/results_FINAL.json
Path: agentic.questions[8].ragas.faithfulness
```
```
Baseline:  0.8889
Agentic:   1.0000
```

---

<a id="bab-44"></a>
## BAB 4.4: ANALISIS METRIK

### 4.4.1 Faithfulness

---

#### ✅ KLAIM: Overall +20.82%

**Tertulis:** "meningkatkan nilai Faithfulness secara signifikan sebesar 20,82% (dari 0,7041 menjadi 0,8507)"

**Status:** ✅ BENAR

**Bukti Data:** Lihat [BAB 4.2: Overall Faithfulness](#bab-42)

---

#### ⚠️ DISCREPANCY: S3 Faithfulness 0.8284 (+55.03%)

**Tertulis:** "lonjakan dari 0,5344 menjadi 0,8284 (+55,03%)"

**Status:** ⚠️ DISCREPANCY — Angka benar: **0.8083 (+51.26%)**

**Bukti Data:**
```
File: data/results/results_FINAL.json

S3 Faithfulness:
  idx=6: mean=0.4250 (scores=[0.4, 0.625, 0.25])
  idx=7: 1.0000
  idx=8: 1.0000

Rata-rata: (0.4250 + 1.0 + 1.0) / 3 = 0.8083
```

**Penjelasan:** Typo — 0.8083 tertulis sebagai 0.8284

---

### 4.4.2 Answer Relevancy

---

#### ✅ KLAIM: Overall +29.86%

**Tertulis:** "meningkat sebesar 29,86% (dari 0,6684 menjadi 0,8680)"

**Status:** ✅ BENAR

**Bukti Data:** Lihat [BAB 4.2: Overall Answer Relevancy](#bab-42)

---

#### ⚠️ DISCREPANCY: Peningkatan Tertinggi Kedua

**Tertulis:** "peningkatan tertinggi kedua setelah Context Precision"

**Status:** ⚠️ DISCREPANCY — Aktual: peringkat **3**, bukan 2

**Bukti Data:**
```
Ranking Peningkatan:
  1. Context Precision:  +95.14%
  2. Context Recall:     +33.33%  ← ini #2
  3. Answer Relevancy:   +29.86%  ← klaim bilang #2
  4. Faithfulness:       +20.82%
  5. Answer Correctness: +16.09%
```

**Penjelasan:** Konteks perbandingan hanya Faithfulness vs AR

---

#### ⚠️ DISCREPANCY: S3 Perbaikan > S1

**Tertulis:** "S2, S3 menunjukkan perbaikan lebih besar dibanding S1"

**Status:** ⚠️ DISCREPANCY — S3 justru **menurun**

**Bukti Data:**
```
Answer Relevancy per kategori:
  S1: 0.5994 → 0.9227 (+53.95%)
  S2: 0.5260 → 0.8860 (+68.44%)  ✓ > S1
  S3: 0.8798 → 0.7953 (-9.60%)   ✗ MENURUN
```

**Penjelasan:** Trade-off — S3 Context Recall naik +50%

---

#### ⚠️ DISCREPANCY: S1 Mendekati Sempurna Kedua Sistem

**Tertulis:** "S1, yang skornya sudah mendekati sempurna pada kedua sistem sejak awal"

**Status:** ⚠️ DISCREPANCY — Baseline S1 = 0.5994 (tidak sempurna)

**Bukti Data:**
```
S1 Answer Relevancy:
  Baseline: 0.5994 (jauh dari sempurna)
  Agentic:  0.9227 (mendekati sempurna)
```

**Penjelasan:** Yang mendekati sempurna hanya S1 Agentic

---

### 4.4.3 Context Precision

---

#### ✅ KLAIM: Overall +95.14%

**Tertulis:** "rasio peningkatan sebesar 95,14% (dari 0,3333 menjadi 0,6504)"

**Status:** ✅ BENAR

**Bukti Data:** Lihat [BAB 4.2: Overall Context Precision](#bab-42)

---

#### ⚠️ DISCREPANCY: idx 5 Majority Vote

**Tertulis:** "2 dari 9 kueri ... (idx 2 dan idx 5), keduanya merupakan kasus yang juga menjalani protokol verifikasi majority vote"

**Status:** ⚠️ DISCREPANCY — idx 5 BUKAN majority vote

**Bukti Data:**
```
File: data/results/results_FINAL.json
Path: config.majority_vote_idxs
Value: [2, 6]  ← bukan [2, 5]

idx=2: dict (majority vote)
idx=5: float (single run)  ← BUKAN majority vote
idx=6: dict (majority vote)
```

**Penjelasan:** Typo — yang majority vote idx 2 dan 6

---

### 4.4.4 Context Recall

---

#### ✅ KLAIM: Overall +33.33%

**Tertulis:** "meningkat signifikan dari 0,6667 ... menjadi 0,8889 ... (+33,33%)"

**Status:** ✅ BENAR

**Bukti Data:** Lihat [BAB 4.2: Overall Context Recall](#bab-42)

---

#### 🔶 PERLU KLAUSULA: idx 8 Konfirmasi Perbaikan

**Tertulis:** "sebagaimana dikonfirmasi oleh studi kasus kueri kedelapan"

**Status:** 🔶 PERLU KLAUSULA — CR idx 8 sudah 1.0 di baseline

**Bukti Data:**
```
idx=8 (S3):
  Context Recall:    1.0000 → 1.0000 (tidak berubah)
  Context Precision: 0.0000 → 0.5000 (membaik)
```

**Penjelasan:** "Konfirmasi" merujuk pada CP, bukan CR

---

<a id="quick-reference"></a>
## QUICK REFERENCE: LOKASI KODE

### File Utama

| File | Fungsi | Path |
|------|--------|------|
| `conventional_rag.py` | Pipeline baseline | `src/conventional_rag.py` |
| `agentic_rag.py` | Pipeline agentic | `src/agentic_rag.py` |
| `evaluate.py` | Evaluasi RAGAS | `src/evaluate.py` |
| `results_FINAL.json` | Data hasil eksperimen | `data/results/results_FINAL.json` |

### Baris Penting per File

#### `src/conventional_rag.py`

| Baris | Kode | Fungsi |
|-------|------|--------|
| 25 | `docs = retriever.invoke(query)` | Single retrieval |
| 41 | `response = llm.invoke(messages)` | Single generate |

#### `src/agentic_rag.py`

| Baris | Kode | Fungsi |
|-------|------|--------|
| 88 | `MAX_ITERATIONS = 5` | Batas iterasi |
| 289 | `iteration = state.get("iteration", 0) + 1` | Increment iterasi |
| 289-294 | Loop condition | Routing logic |

#### `src/evaluate.py`

| Baris | Kode | Fungsi |
|-------|------|--------|
| 210 | `search_kwargs={"k": 3}` | Top-K parameter |

### Data Path di `results_FINAL.json`

| Path | Isi |
|------|-----|
| `config.majority_vote_idxs` | [2, 6] |
| `overall_metrics.faithfulness` | {baseline, agentic} |
| `overall_metrics.answer_relevancy` | {baseline, agentic} |
| `overall_metrics.context_precision` | {baseline, agentic} |
| `overall_metrics.context_recall` | {baseline, agentic} |
| `baseline.questions[idx].ragas.{metric}` | float |
| `agentic.questions[idx].ragas.{metric}` | float atau dict (majority vote) |

### Majorit Vote Structure

```json
{
  "mean": 0.425,
  "std": 0.1887,
  "scores": [0.4, 0.625, 0.25]
}
```

---

## RINGKASAN STATUS

### Semua Klaim

| Section | Total | ✅ BENAR | ⚠️ DISCREPANCY | 🔶 PERLU KLAUSULA |
|---------|-------|----------|----------------|-------------------|
| 4.1.2 Baseline | 4 | 4 | 0 | 0 |
| 4.1.3 Agentic | 4 | 4 | 0 | 0 |
| 4.2 Hasil RAGAS | 4 | 4 | 0 | 0 |
| 4.3 Kompleksitas | 5 | 5 | 0 | 0 |
| 4.4.1 Faithfulness | 2 | 1 | 1 | 0 |
| 4.4.2 Answer Relevancy | 4 | 1 | 3 | 0 |
| 4.4.3 Context Precision | 2 | 1 | 1 | 0 |
| 4.4.4 Context Recall | 2 | 1 | 0 | 1 |
| **TOTAL** | **27** | **21** | **5** | **1** |

### Klaim yang Discrepancy

| # | Section | Klaim | Angka Benar |
|---|---------|-------|-------------|
| 1 | 4.4.1 | S3 Faithfulness 0.8284 | 0.8083 |
| 2 | 4.4.2 | AR peringkat 2 | Peringkat 3 |
| 3 | 4.4.2 | S3 AR meningkat | S3 AR -9.60% |
| 4 | 4.4.2 | S1 "kedua sistem" | Hanya agentic |
| 5 | 4.4.3 | idx 5 majority vote | idx 5 single run |

---

**Dokumen ini disiapkan:** Agustus 2026
**Berdasarkan:** Verifikasi kode + `data/results/results_FINAL.json`
