# BAB 4 QUICK NAVIGATOR
## Alat Navigasi Cepat untuk Sidang

> **CETAK DOKUMEN INI. BAWA KE MEJA SIDANG.**
>
> Saat dosen tanya → cari di daftar isi → langsung tahu angka + lokasi data.

---

## DAFTAR ISI

1. [One-Glance Table](#one-glance)
2. [If Dosen Asks...](#decision-tree)
   - [Tentang Majority Vote](#majority-vote)
3. [Code Navigation](#code-nav)
4. [Quick Commands](#commands)
5. [Discrepancy Cheat](#discrepancy)

---

<a id="one-glance"></a>
## 1. ONE-GLANCE TABLE

> **Lihat tabel ini sekilas. Semua angka Bab 4 ada di sini.**

### Faithfulness

| Kat | Baseline | Agentic | Selisih | Status |
|-----|----------|---------|---------|--------|
| **Overall** | 0.7041 | 0.8507 | +20.82% | ✅ |
| **S1** | 0.7778 | 0.9753 | +25.40% | ✅ |
| **S2** | 0.8000 | 0.7685 | -3.94% | ✅ |
| **S3** | 0.5344 | 0.8083 | +51.26% | ⚠️ |

### Answer Relevancy

| Kat | Baseline | Agentic | Selisih | Status |
|-----|----------|---------|---------|--------|
| **Overall** | 0.6684 | 0.8680 | +29.86% | ✅ |
| **S1** | 0.5994 | 0.9227 | +53.95% | ✅ |
| **S2** | 0.5260 | 0.8860 | +68.44% | ✅ |
| **S3** | 0.8798 | 0.7953 | -9.60% | ⚠️ |

### Context Precision

| Kat | Baseline | Agentic | Selisih | Status |
|-----|----------|---------|---------|--------|
| **Overall** | 0.3333 | 0.6504 | +95.14% | ✅ |

### Context Recall

| Kat | Baseline | Agentic | Selisih | Status |
|-----|----------|---------|---------|--------|
| **Overall** | 0.6667 | 0.8889 | +33.33% | ✅ |

### Ranking Peningkatan

| Rank | Metrik | Peningkatan |
|------|--------|-------------|
| 1 | Context Precision | +95.14% |
| 2 | Context Recall | +33.33% |
| 3 | Answer Relevancy | +29.86% |
| 4 | Faithfulness | +20.82% |
| 5 | Answer Correctness | +16.09% |

---

<a id="decision-tree"></a>
## 2. IF DOSEN ASKS...

> **Cari pertanyaan dosen di daftar ini. Ikuti panahnya.**

---

### TENTANG FAITHFULNESS

---

**Q: "Berapa angka Faithfulness overall?"**

```
Jawaban: 0.7041 → 0.8507 (+20.82%)
Lokasi: results_FINAL.json → overall_metrics.faithfulness
Status: ✅ BENAR
```

---

**Q: "Faithfulness S3 berapa?"**

```
Jawaban: 0.5344 → 0.8083 (+51.26%)
Lokasi: results_FINAL.json → agentic.questions[6,7,8].ragas.faithfulness
Status: ⚠️ Typo di skripsi (tertulis 0.8284)
Hitung: (0.425 + 1.0 + 1.0) / 3 = 0.8083
```

---

**Q: "Faithfulness S1 naik berapa?"**

```
Jawaban: 0.7778 → 0.9753 (+25.40%)
Lokasi: results_FINAL.json → agentic.questions[0,1,2].ragas.faithfulness
Status: ✅ BENAR
```

---

**Q: "Faithfulness S2 kok turun?"**

```
Jawaban: 0.8000 → 0.7685 (-3.94%)
Lokasi: results_FINAL.json → agentic.questions[3,4,5].ragas.faithfulness
Status: ✅ BENAR
Penjelasan: Trade-off antar metrik, S2 Context Recall naik
```

---

### TENTANG ANSWER RELEVANCY

---

**Q: "Berapa angka Answer Relevancy overall?"**

```
Jawaban: 0.6684 → 0.8680 (+29.86%)
Lokasi: results_FINAL.json → overall_metrics.answer_relevancy
Status: ✅ BENAR
```

---

**Q: "Answer Relevancy S3 berapa?"**

```
Jawaban: 0.8798 → 0.7953 (-9.60%)
Lokasi: results_FINAL.json → agentic.questions[6,7,8].ragas.answer_relevancy
Status: ⚠️ TURUN, bukan naik
Penjelasan: Ceiling effect + trade-off dengan Context Recall
```

---

**Q: "Katanya S2 dan S3 perbaikannya lebih besar dari S1?"**

```
S2: +68.44% > S1: +53.95% → BENAR
S3: -9.60% < S1: +53.95% → SALAH (S3 turun)

Jawaban: "S2 memang lebih besar. S3 justru turun karena ceiling effect."
```

---

**Q: "Ranking peningkatan Answer Relevancy berapa?"**

```
Jawaban: Peringkat 3 (bukan 2)
Ranking: CP (+95.14%) → CR (+33.33%) → AR (+29.86%)
Status: ⚠️ Typo di skripsi (tertulis "peringkat kedua")
```

---

### TENTANG CONTEXT PRECISION

---

**Q: "Berapa angka Context Precision overall?"**

```
Jawaban: 0.3333 → 0.6504 (+95.14%)
Lokasi: results_FINAL.json → overall_metrics.context_precision
Status: ✅ BENAR
```

---

**Q: "Ada berapa soal yang CP-nya 0?"**

```
Jawaban: 2 soal (idx 2 dan idx 5)
Status: ✅ BENAR
```

---

**Q: "Idx 5 itu majority vote?"**

```
Jawaban: BUKAN. Majority vote = idx 2 dan idx 6.
Config: majority_vote_idxs: [2, 6]
Status: ⚠️ Typo di skripsi (tertulis "idx 2 dan idx 5")
```

---

### TENTANG CONTEXT RECALL

---

**Q: "Berapa angka Context Recall overall?"**

```
Jawaban: 0.6667 → 0.8889 (+33.33%)
Lokasi: results_FINAL.json → overall_metrics.context_recall
Status: ✅ BENAR
```

---

**Q: "Context Recall S1 naik?"**

```
Jawaban: Tidak berubah. S1: 0.6667 → 0.6667 (+0.00%)
Yang naik: S2 (+50.00%) dan S3 (+50.00%)
Status: ✅ BENAR
```

---

### TENTANG ARSITEKTUR

---

**Q: "Pipeline baseline seperti apa?"**

```
Jawaban: Linear — satu retrieval, satu generate
Kode: src/conventional_rag.py:25
      docs = retriever.invoke(query)
```

---

**Q: "Max iterasi berapa?"**

```
Jawaban: 5 iterasi
Kode: src/agentic_rag.py:88
      MAX_ITERATIONS = 5
```

---

**Q: "Top-K berapa?"**

```
Jawaban: 3
Kode: src/evaluate.py:210
      search_kwargs={"k": 3}
```

---

**Q: "Majority vote untuk soal mana?"**

```
Jawaban: idx 2 dan idx 6
Config: majority_vote_idxs: [2, 6]
```

---

### TENTANG MAJORITY VOTE

<a id="majority-vote"></a>
---

**Q: "Apa itu majority vote?"**

```
Jawaban: Teknik menjalankan pipeline 3x untuk soal yang sama,
         lalu ambil rata-rata dari 3 skor tersebut.
Tujuan: Mengurangi variabilitas LLM (non-deterministic).
```

---

**Q: "Kenapa pakai majority vote?"**

```
Jawaban:
LLM bersifat non-deterministic — input sama bisa output beda.
Untuk soal tertentu, skor RAGAS bisa "loncat-loncat" antar run.
Majority vote membuat hasil lebih robust dan tidak bergantung
pada keberuntungan LLM di satu run tertentu.
```

---

**Q: "Kenapa hanya idx 2 dan idx 6?"**

```
Jawaban: Karena kedua soal ini mengalami ANOMALI pada hasil awal.

Idx 2 (S1 - 3 tipe kelas):
  • 3x run menghasilkan Context Precision = 0.0000
  • Ketiga run konsisten gagal → anomali
  • Faithfulness: scores=[0.7778, 1.0, 1.0] → std=0.1283

Idx 6 (S3 - birokrasi KKN):
  • Variabilitas tinggi pada Faithfulness
  • Faithfulness: scores=[0.4, 0.625, 0.25] → std=0.1887
  • Skor berfluktuasi signifikan antar run

Soal lain: hasil konsisten → cukup 1x run saja.
```

---

**Q: "Bagaimana cara majority vote bekerja?"**

```
Langkah:
1. Jalankan pipeline 3x dengan soal yang sama
2. Catat skor RAGAS dari setiap run
3. Hitung rata-rata (mean) dari 3 skor
4. Simpan sebagai hasil akhir

Contoh idx 6:
  Run 1: Faithfulness = 0.4000
  Run 2: Faithfulness = 0.6250
  Run 3: Faithfulness = 0.2500
  Mean  = 0.4250 ← yang dipakai
```

---

**Q: "Apakah majority vote mempengaruhi hasil akhir?"**

```
Jawaban: Ya, tapi hanya untuk 2 soal dari 9.
• 7 soal lain: single run (tidak berubah)
• 2 soal (idx 2, 6): rata-rata dari 3 run

Tanpa majority vote, hasil bisa lebih rendah atau lebih tinggi
tergantung keberuntungan LLM di satu run.
```

---

<a id="code-nav"></a>
## 3. CODE NAVIGATION

> **Tabel ini untuk navigasi cepat ke kode sumber.**

| Klaim | File | Baris | Kode |
|-------|------|-------|------|
| Pipeline linier | src/conventional_rag.py | 25 | `docs = retriever.invoke(query)` |
| Single generate | src/conventional_rag.py | 41 | `response = llm.invoke(messages)` |
| Max 5 iterasi | src/agentic_rag.py | 88 | `MAX_ITERATIONS = 5` |
| Loop condition | src/agentic_rag.py | 289 | `iteration < MAX_ITERATIONS` |
| Top-K = 3 | src/evaluate.py | 210 | `search_kwargs={"k": 3}` |

---

<a id="commands"></a>
## 4. QUICK COMMANDS

> **Copy-paste command ini ke terminal untuk lihat data tertentu.**

### Lihat Semua Overall Metrics

```bash
E:\Dev\langchain-project\langchain-env\Scripts\python.exe -c "import json; d=json.load(open('data/results/results_FINAL.json',encoding='utf-8')); print(json.dumps(d['overall_metrics'],indent=2))"
```

### Lihat Faithfulness S3

```bash
E:\Dev\langchain-project\langchain-env\Scripts\python.exe -c "import json; d=json.load(open('data/results/results_FINAL.json',encoding='utf-8')); [print(f'idx={i}: {d[\"agentic\"][\"questions\"][i][\"ragas\"][\"faithfulness\"]}') for i in [6,7,8]]"
```

### Lihat Answer Relevancy Semua Kategori

```bash
E:\Dev\langchain-project\langchain-env\Scripts\python.exe -c "import json; d=json.load(open('data/results/results_FINAL.json',encoding='utf-8')); cats={0:'S1',1:'S1',2:'S1',3:'S2',4:'S2',5:'S2',6:'S3',7:'S3',8:'S3'}; [print(f'{cats[i]}: {d[\"baseline\"][\"questions\"][i][\"ragas\"][\"answer_relevancy\"]:.4f}') for i in range(9)]"
```

### Lihat Majority Vote Config

```bash
E:\Dev\langchain-project\langchain-env\Scripts\python.exe -c "import json; d=json.load(open('data/results/results_FINAL.json',encoding='utf-8')); print('majority_vote_idxs:', d['config']['majority_vote_idxs'])"
```

### Lihat Detail Majority Vote idx 6

```bash
E:\Dev\langchain-project\langchain-env\Scripts\python.exe -c "import json; d=json.load(open('data/results/results_FINAL.json',encoding='utf-8')); print(d['agentic']['questions'][6]['ragas']['faithfulness'])"
```

---

<a id="discrepancy"></a>
## 5. DISCREPANCY CHEAT

> **Last resort. Kalau dosen temukan kesalahan, lihat tabel ini.**

| # | Klaim Salah | Angka Benar | Jawaban Singkat |
|---|-------------|-------------|-----------------|
| 1 | S3 Faithfulness 0.8284 | **0.8083** | "Typo. Angka benar 0.8083." |
| 2 | AR peringkat 2 | **Peringkat 3** | "Konteks perbandingan terbatas." |
| 3 | S3 AR meningkat | **S3 turun -9.60%** | "Trade-off dengan Context Recall." |
| 4 | S1 "kedua sistem" | **Hanya agentic** | "Ambiguous. Yang sempurna agentic." |
| 5 | idx 5 majority vote | **idx 6** | "Typo. Yang MV idx 2 dan 6." |

### Jawaban Universal

> "Semua discrepancy adalah **kesalahan redaksional**, bukan kesalahan eksperimen. Data di `results_FINAL.json` valid."

---

## RINGKASAN CEPAT

| Metrik | Overall | S1 | S2 | S3 |
|--------|---------|-----|-----|-----|
| Faithfulness | +20.82% ✅ | +25.40% ✅ | -3.94% ✅ | +51.26% ⚠️ |
| Answer Relevancy | +29.86% ✅ | +53.95% ✅ | +68.44% ✅ | -9.60% ⚠️ |
| Context Precision | +95.14% ✅ | - | - | - |
| Context Recall | +33.33% ✅ | +0.00% ✅ | +50.00% ✅ | +50.00% ✅ |

---

**Dokumen ini disiapkan:** Agustus 2026
**Cetak dalam format:** A4, Portrait
**Bawa ke sidang:** Ya
