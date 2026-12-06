# Verifikasi Klaim Skripsi: Analisis Metrik Context Recall dan Identifikasi Batasan Sistem

## Klaim yang Diverifikasi

> 4.4.4 Analisis Metrik Context Recall dan Identifikasi Batasan Sistem
>
> Metrik Context Recall meningkat signifikan dari 0,6667 pada sistem baseline menjadi 0,8889 pada sistem Self-Correcting Agent (+33,33%), mengukur sejauh mana sistem berhasil mengekstraksi seluruh dokumen yang dibutuhkan untuk menjawab ground truth secara lengkap. Stagnansi yang teramati pada iterasi awal penelitian ini terbukti bersumber dari strategi chunking yang saat itu memfragmentasi informasi terkait ke dalam beberapa segmen independen; penyesuaian parameter segmentasi yang diuraikan pada Sub-bab 4.1.1 berhasil menyatukan sebagian besar informasi tersebut, sebagaimana dikonfirmasi oleh studi kasus kueri kedelapan pada Sub-bab 4.3.
>
> Meskipun demikian, perbaikan ini belum menyelesaikan seluruh keterbatasan. Studi kasus kueri ketiga (Sub-bab 4.3) menunjukkan bahwa ketika informasi terkait berada pada cabang struktur dokumen yang independen secara hierarkis bukan sekadar terpisah antar-sub-heading penyesuaian parameter chunking saja tidak cukup untuk menjangkaunya. Batasan struktural ini dibahas lebih lanjut sebagai arah pengembangan pada Bab V.

---

## Sub-Klaim & Status Verifikasi

| # | Sub-Klaim | Status |
|---|-----------|--------|
| 1 | Overall: +33.33% (0.6667→0.8889) | **BENAR** |
| 2 | Kueri kedelapan (idx 8) konfirmasi perbaikan | **PERLU KLAUSULA** |
| 3 | Kueri ketiga (idx 2) menunjukkan batasan chunking | **BENAR** |

---

## Bukti Detail

### 1. Overall Context Recall — BENAR

**File:** `data/results/results_FINAL.json`

```
Baseline:  0.6667
Agentic:   0.8889
Peningkatan: +33.33%
```

**Klaim:** "+33,33% (dari 0,6667 menjadi 0,8889)" → **BENAR**

---

### 2. Context Recall per soal — Data Lengkap

**File:** `data/results/results_FINAL.json`

```
Idx   Kat   Baseline  Agentic  Selisih
 0    S1    1.0000    1.0000    0.0000  (sudah sempurna)
 1    S1    1.0000    1.0000    0.0000  (sudah sempurna)
 2    S1    0.0000    0.0000    0.0000  ← TIDAK BERUBAH
 3    S2    1.0000    1.0000    0.0000  (sudah sempurna)
 4    S2    0.5000    1.0000   +0.5000  (membaik)
 5    S2    0.5000    1.0000   +0.5000  (membaik)
 6    S3    0.5000    1.0000   +0.5000  (membaik)
 7    S3    0.5000    1.0000   +0.5000  (membaik)
 8    S3    1.0000    1.0000    0.0000  (sudah sempurna)
```

**Context Recall per kategori:**

```
S1: 0.6667 -> 0.6667 (+0.00%)  ← TIDAK BERUBAH
S2: 0.6667 -> 1.0000 (+50.00%)
S3: 0.6667 -> 1.0000 (+50.00%)
```

---

### 3. Klaim "studi kasus kueri kedelapan konfirmasi perbaikan" — PERLU KLAUSULA

**Klaim Skripsi:** "penyesuaian parameter segmentasi... berhasil menyatukan sebagian besar informasi tersebut, sebagaimana dikonfirmasi oleh studi kasus kueri kedelapan pada Sub-bab 4.3"

**Data Aktual idx 8 (S3):**

```
Context Recall:  1.0000 -> 1.0000  (TIDAK BERUBAH)
Context Precision: 0.0000 -> 0.5000 (MEMBAIK)
```

**Analisis:**
- Context Recall idx 8 sudah **sempurna (1.0)** di baseline → tidak ada ruang untuk perbaikan
- Namun Context Precision idx 8 meningkat dari 0.0 ke 0.5 → ada perbaikan kualitas retrieval

**Status:** **PERLU KLAUSULA** — Klaim secara teknis tidak salah, tetapi perlu dijelaskan bahwa idx 8 sudah memiliki CR=1.0 di baseline, sehingga "konfirmasi perbaikan" merujuk pada kualitas retrieval (CP meningkat), bukan pada CR itu sendiri.

**Rekomendasi:** Perjelas apakah "konfirmasi" merujuk pada:
1. Context Recall idx 8 (tidak berubah, sudah 1.0)
2. Context Precision idx 8 (meningkat dari 0.0 ke 0.5)
3. Qualitative improvement dari case study di Bab 4.3

---

### 4. Klaim "kueri ketiga (idx 2) menunjukkan batasan chunking" — BENAR

**Klaim Skripsi:** "Studi kasus kueri ketiga (Sub-bab 4.3) menunjukkan bahwa ketika informasi terkait berada pada cabang struktur dokumen yang independen secara hierarkis... penyesuaian parameter chunking saja tidak cukup untuk menjangkaunya"

**Data Aktual idx 2 (S1):**

```
Context Recall:    0.0000 -> 0.0000  (TIDAK BERUBAH)
Context Precision: 0.0000 -> 0.0000  (TIDAK BERUBAH)
```

**Analisis:**
- idx 2 memiliki CR=0 dan CP=0 di **kedua sistem** (baseline maupun agentic)
- Tidak ada perbaikan sama sekali untuk idx 2
- Konsisten dengan klaim bahwa "penyesuaian parameter chunking saja tidak cukup"

**Status:** **BENAR** — Data mendukung klaim bahwa idx 2 tidak mengalami perbaikan, yang mengindikasikan batasan struktural.

---

## Ringkasan Status

| Sub-Klaim | Status | Catatan |
|-----------|--------|---------|
| Overall +33.33% | **BENAR** | Angka persis |
| Kueri kedelapan konfirmasi perbaikan | **PERLU KLAUSULA** | CR idx 8 sudah 1.0 di baseline |
| Kueri ketiga tunjukkan batasan | **BENAR** | CR idx 2 = 0 di kedua sistem |

**Total: 2 BENAR, 1 PERLU KLAUSULA**

---

## File Terkait

| File | Fungsi |
|------|--------|
| `data/results/results_FINAL.json` | Data hasil eksperimen |
