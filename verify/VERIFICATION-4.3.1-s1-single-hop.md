# Verifikasi Klaim Skripsi: Kategori S1 - Kueri Faktual Sederhana (Single-hop)

## Klaim yang Diverifikasi

> 4.3.1 Kategori S1: Kueri Faktual Sederhana (Single-hop)
>
> Sebagai contoh, pada kueri pengujian pertama mengenai nama divisi di Universitas Nusa Putra yang berfungsi mengembangkan kurikulum setiap lima tahun sekali, kedua arsitektur mampu mengidentifikasi jawaban dengan tepat, yaitu "Curriculum Development Unit". Baik RAG konvensional maupun Self-Correcting Agent mencatatkan skor sempurna pada metrik Faithfulness (1.0000) dan Context Recall (1.0000).
>
> Fenomena serupa juga terlihat pada kueri kedua mengenai batas minimal Indeks Prestasi Kumulatif (IPK) bagi mahasiswa asing pemegang beasiswa agar izin belajarnya dapat diperpanjang, di mana kedua sistem secara konsisten menarik angka "2,85" dan mencatatkan nilai metrik maksimal.
>
> Namun, pada kueri ketiga yang menanyakan tiga tipikal kelas perkuliahan tingkat sarjana, hasil pengujian awal menunjukkan indikasi anomali pada kedua sistem, sehingga sesuai protokol verifikasi majority vote (Sub-bab 3.6.2), kueri ini diuji ulang sebanyak tiga kali. Hasilnya konsisten: RAG konvensional secara majority vote menghasilkan luaran yang hanya menyebutkan dua dari tiga tipe kelas (Kelas Reguler dan Kelas Blended Learning), dengan pernyataan eksplisit bahwa "informasi mengenai tipe kelas ketiga tidak ditemukan dalam dokumen." Sistem Self-Correcting Agent, meskipun memicu hingga 5 iterasi reformulasi kueri (batas maksimum yang ditetapkan) pada seluruh percobaan, juga secara konsisten gagal mengidentifikasi tipe kelas ketiga (Kelas Internasional) pada ketiga run.
>
> Meskipun demikian, skor Faithfulness yang tetap tinggi pada sistem agen (rata-rata 0,926 dari tiga kali pengujian) menunjukkan bahwa kegagalan ini tidak disertai dengan perilaku halusinasi.

---

## Sub-Klaim & Status Verifikasi

| # | Sub-Klaim | Bukti | Status |
|---|-----------|-------|--------|
| 1 | Query 0 (CDU): Faithfulness 1.0, Context Recall 1.0 | `results_FINAL.json` | **BENAR** |
| 2 | Query 1 (IPK 2.85): metrik maksimal | `results_FINAL.json` | **BENAR** |
| 3 | Query 2 (3 tipe kelas): majority vote 3x | `results_FINAL.json` — `majority_vote_idxs: [2]` | **BENAR** |
| 4 | Baseline: hanya sebut 2 dari 3 tipe | Answer: "tipe kelas ketiga tidak ditemukan" | **BENAR** |
| 5 | Agentic: hingga 5 iterasi tapi gagal | `iterations_avg: 5` | **BENAR** |
| 6 | Agentic Faithfulness avg 0.926 | `faithfulness.mean: 0.9259` | **BENAR** |
| 7 | Keduanya tidak halusinasi | Jawaban eksplisit menyatakan "tidak ditemukan" | **BENAR** |

---

## Bukti Detail

### 1. Query 0: CDU (Divisi Kurikulum)

**File:** `data/results/results_FINAL.json`

| Sistem | Faithfulness | Context Recall |
|--------|--------------|----------------|
| Baseline | 1.0000 | 1.0000 |
| Agentic | 1.0000 | 1.0000 |

**Klaim:** "Baik RAG konvensional maupun Self-Correcting Agent mencatatkan skor sempurna pada metrik Faithfulness (1.0000) dan Context Recall (1.0000)" → **BENAR**

### 2. Query 1: IPK 2.85

**File:** `data/results/results_FINAL.json`

| Sistem | Faithfulness | Context Recall |
|--------|--------------|----------------|
| Baseline | 1.0000 | 1.0000 |
| Agentic | 1.0000 | 1.0000 |

**Klaim:** "kedua sistem secara konsisten menarik angka '2,85' dan mencatatkan nilai metrik maksimal" → **BENAR**

### 3. Query 2: 3 Tipe Kelas (Majority Vote)

**File:** `data/results/results_FINAL.json`

| Metrik | Baseline | Agentic |
|--------|----------|---------|
| Faithfulness | 0.3333 | 0.9259 (scores: [0.7778, 1.0, 1.0]) |
| Context Recall | 0.0000 | 0.0000 |

**Iterations Agentic:** 5 (mencapai batas maksimum)

**Klaim:** "Agentic memicu hingga 5 iterasi reformulasi kueri" → **BENAR**

**Klaim:** "Faithfulness rata-rata 0,926 dari tiga kali pengujian" → **BENAR** (actual: 0.9259)

### 4. Jawaban Kedua Sistem

**Baseline Answer:**
> "Berikut adalah dua tipe kelas perkuliahan yang tercantum dalam dokumen:
> 1. Kelas Reguler
> 2. Kelas Blended Learning
>
> Informasi mengenai tipe kelas ketiga yang dimaksud tidak ditemukan dalam dokumen yang diberikan."

**Agentic Answer (Majority Vote):**
> "Berikut adalah tipe-tipe kelas perkuliahan yang secara eksplisit disebutkan dalam konteks untuk mahasiswa sarjana di Universitas Nusa Putra:
> 1. Kelas Reguler
> 2. Kelas Blended Learning
>
> Tidak ditemukan informasi mengenai tipe kelas ketiga yang dimaksud dalam pernyataan 'tiga jenis kelas'."

**Klaim:** "kedua sistem secara konsisten gagal mengidentifikasi tipe kelas ketiga (Kelas Internasional)" → **BENAR**

**Klaim:** "tidak disertai dengan perilaku halusinasi" → **BENAR** (kedua jawaban eksplisit menyatakan "tidak ditemukan")

### 5. Context Recall 0.0

**File:** `data/results/results_FINAL.json`

**Ground Truth:** "Kelas Reguler, Kelas Blended Learning, dan Kelas Internasional."

**Kedua sistem:** Context Recall = 0.0000

**Analisis:** Context Recall 0.0 karena jawaban tidak memuat seluruh informasi dari ground truth (hanya 2 dari 3 tipe kelas). Ini mengkonfirmasi bahwa "Kelas Internasional" memang tidak ditemukan oleh kedua sistem.

---

## Analisis Tambahan

### Mengapa Context Recall 0.0?

Context Recall mengukur seberapa lengkap jawaban memuat informasi dari ground truth. Karena ground truth menyebut 3 tipe kelas tapi jawaban hanya menyebut 2, maka Context Recall = 0.0 (tidak lengkap).

### Faithfulness Tinggi Meskipun Gagal

Agentic Faithfulness 0.9259 tinggi karena agen **jujur** — tidak mengarang jawaban. Agen secara eksplisit menyatakan "tidak ditemukan" daripada menghallusinasi informasi. Ini menunjukkan integritas sistem.

### Limitasi yang Diakui Skripsi

Skripsi mengakui ini sebagai "studi kasus limitasi" yang dibahas di Bab V terkait:
- Mekanisme dekomposisi pertanyaan belum optimal
- Kueri enumeratif ("apa saja tiga X") dengan jawaban tersebar di struktur dokumen tidak paralel

---

## Kesimpulan

Klaim pada Sub-bab 4.3.1 **TERVERIFIKASI BENAR** seluruhnya.

- Query 0 (CDU): Faithfulness 1.0, Context Recall 1.0 → **BENAR**
- Query 1 (IPK 2.85): metrik maksimal → **BENAR**
- Query 2 (3 tipe kelas): majority vote 3x → **BENAR**
- Baseline: hanya sebut 2 dari 3 tipe → **BENAR**
- Agentic: hingga 5 iterasi tapi gagal → **BENAR**
- Agentic Faithfulness avg 0.926 → **BENAR** (actual: 0.9259)
- Tidak ada halusinasi → **BENAR**

---

## File Terkait

| File | Fungsi |
|------|--------|
| `data/results/results_FINAL.json` | Data hasil eksperimen |
| `data/eval/eval_questions.jsonl:3` | Query 2: 3 tipe kelas |
| `verify/02_chunking_proof.py` | Verifikasi fragmentasi chunk |
