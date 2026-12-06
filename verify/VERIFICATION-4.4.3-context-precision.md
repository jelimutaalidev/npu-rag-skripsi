# Verifikasi Klaim Skripsi: Analisis Metrik Context Precision dan Keberhasilan Reformulasi Kueri

## Klaim yang Diverifikasi

> 4.4.3 Analisis Metrik Context Precision dan Keberhasilan Reformulasi Kueri
>
> Loncatan performa paling dramatis terjadi pada metrik Context Precision, dengan rasio peningkatan sebesar 95,14% (dari 0,3333 menjadi 0,6504) nilai 0,3333 pada sistem baseline mengonfirmasi hipotesis awal penelitian bahwa struktur teks dwibahasa (Indonesia-Inggris) menyebabkan distraksi semantik yang parah pada algoritma pencarian vektor. Meskipun demikian, peningkatan ini tidak merata di seluruh kueri: 2 dari 9 kueri pada sistem yang diusulkan tetap mencatatkan Context Precision 0,0000 (idx 2 dan idx 5), keduanya merupakan kasus yang juga menjalani protokol verifikasi majority vote akibat anomali pada hasil awal. Temuan ini mengindikasikan bahwa reformulasi kueri efektif meningkatkan presisi peringkat dokumen secara agregat, namun belum sepenuhnya menjangkau kasus di mana distraksi semantik bersumber dari struktur dokumen itu sendiri, bukan sekadar pemilihan kata kunci pencarian.

---

## Sub-Klaim & Status Verifikasi

| # | Sub-Klaim | Status |
|---|-----------|--------|
| 1 | Overall: +95.14% (0.3333→0.6504) | **BENAR** |
| 2 | 2 dari 9 kueri tetap CP=0 (idx 2 dan 5) | **BENAR** |
| 3 | Keduanya menjalani protokol majority vote | **SALAH** |

---

## Bukti Detail

### 1. Overall Context Precision — BENAR

**File:** `data/results/results_FINAL.json`

```
Baseline:  0.3333
Agentic:   0.6504
Peningkatan: +95.14%
```

**Klaim:** "+95,14% (dari 0,3333 menjadi 0,6504)" → **BENAR**

---

### 2. 2 dari 9 kueri tetap CP=0 — BENAR

**File:** `data/results/results_FINAL.json`

```
Agentic Context Precision per soal:
idx=0: 1.0000
idx=1: 1.0000
idx=2: 0.0000  ← CP=0
idx=3: 1.0000
idx=4: 1.0000
idx=5: 0.0000  ← CP=0
idx=6: 0.8532
idx=7: 0.5000
idx=8: 0.5000
```

**Klaim:** "2 dari 9 kueri tetap mencatatkan Context Precision 0,0000 (idx 2 dan idx 5)" → **BENAR**

---

### 3. Keduanya majority vote — SALAH ⚠️

**Klaim Skripsi:** "keduanya merupakan kasus yang juga menjalani protokol verifikasi majority vote akibat anomali pada hasil awal"

**Data Aktual:**

```
Config majority_vote_idxs: [2, 6]
```

| Idx | Klaim Majority Vote | Aktual Majority Vote | Status |
|-----|---------------------|---------------------|--------|
| 2 | YA | YA | BENAR |
| 5 | YA | **TIDAK** | **SALAH** |

**Detail Raw Data Agentic:**

```
idx=2: dict (majority vote)
  mean: 0.0000
  scores: [0.0, 0.0, 0.0]

idx=5: float (single run, BUKAN majority vote)
  value: 0.0000

idx=6: dict (majority vote)  ← ini yang majority vote, bukan idx 5
  mean: 0.8532
  scores: [0.8042, 1.0, 0.7556]
```

**Status:** **SALAH** — Hanya **idx 2** yang majority vote. **Idx 5 BUKAN** majority vote (hanya single run). Yang majority vote adalah idx 2 dan idx 6, bukan idx 2 dan idx 5.

**Rekomendasi:** Ganti "idx 2 dan idx 5" dengan "idx 2" saja, atau ganti dengan "idx 2 dan idx 6" jika merujuk ke majority vote.

---

## Ringkasan Status

| Sub-Klaim | Status |
|-----------|--------|
| Overall +95.14% | **BENAR** |
| 2 kueri tetap CP=0 (idx 2, 5) | **BENAR** |
| Keduanya majority vote | **SALAH** (idx 5 bukan majority vote) |

**Total: 2 BENAR, 1 SALAH**

---

## File Terkait

| File | Fungsi |
|------|--------|
| `data/results/results_FINAL.json` | Data hasil eksperimen |
| `AGENTS.md` | Konfigurasi `majority_vote_idxs: [2, 6]` |
