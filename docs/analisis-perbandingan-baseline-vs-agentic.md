# Analisis Perbandingan Baseline vs Agentic — Kueri Idx 5

**Pertanyaan:** *"Apa saja rincian spesifik dari 8 sertifikat kompetensi dan 6 partisipasi kegiatan ilmiah yang diwajibkan sebagai syarat mutlak agar mahasiswa dapat mengikuti Sidang Final Project?"*

---

## 1. RAGAS Scores

| Metrik | Baseline | Agentic | Improvement |
|--------|:-------:|:-------:|:----------:|
| Context Recall | 0,5000 | **1,0000** | **+100%** |
| Answer Correctness | 0,5784 | **0,7961** | **+37,6%** |
| Faithfulness | 0,9000 | 0,8889 | ~ (fluktuasi) |
| Context Precision | 0,0000 | 0,0000 | ~ |
| Answer Relevancy | 0,9216 | 0,8281 | ~ |

*Sumber: `results_FINAL.json` baseline.questions[5].ragas dan agentic.questions[5].ragas*

---

## 2. Perbandingan Output

### 2.1 Bagian 1: 8 Sertifikat Kompetensi

| Aspek | Baseline | Agentic |
|-------|----------|---------|
| 4 sertifikat umum | Inggris, Bahasa PBB, Public Speaking, TPA | Inggris, Bahasa PBB, Public Speaking, TPA |
| 4 sertifikat prodi | Dijelaskan per-prodi | Dijelaskan per-prodi |
| SKPI & persyaratan FP | Disebut | Disebut |
| **Kesimpulan** | ✅ Sesuai ground truth | ✅ Sesuai ground truth |

### 2.2 Bagian 2: 6 Partisipasi Kegiatan Ilmiah

| Aspek | Ground Truth | Baseline (❌) | Agentic (✅) |
|-------|:-----------:|:-----------:|:-----------:|
| Seminar | **2**: 1 di prodi + 1 luar prodi | Disebut 1 jenis umum | **2**: di prodi + luar prodi |
| Konferensi | **2**: 1 linier + 1 luar keilmuan | Disebut 1 jenis umum | **2**: linier + luar keilmuan |
| Workshop | **2**: 1 oleh mhs di prodi + 1 luar | Disebut 1 jenis umum | **2**: oleh mhs di prodi + luar |
| Kuliah Umum | **BUKAN** syarat 6 kegiatan | ❌ Invented "kuliah umum" | ✅ Tidak disebut |
| Pembagian 2+2+2 | Eksplisit | ❌ Tidak ditemukan | ✅ Lengkap |
| Audiens/peserta | 2x hadir sbg peserta | ❌ Tidak disebut | ✅ 2x sbg peserta/audiens |

---

## 3. Akar Masalah

### Baseline — Gagal karena 1x Retrieve

```
1 query → retrieve 3 chunks → generate
```

- Query: *"8 sertifikat kompetensi 6 partisipasi kegiatan ilmiah syarat sidang final project"*
- 3 chunks yang diretrieve:
  - **Section 2.11.3** → isinya sertifikat (✅)
  - **Section 3.8.1** → isinya sertifikat mahasiswa asing (✅, redundant)
  - **Section 4.8** → isinya menyebut 4 jenis kegiatan saja, **tanpa rincian 2+2+2** (❌)
- Section **4.8** adalah section umum tentang kegiatan kemahasiswaan, bukan spesifik syarat FP
- Akibatnya: LLM menjawab parsial dan **hallucinate** "kuliah umum" yang tidak ada di ground truth

### Agentic — Berhasil via 2 Iterasi Retrieval

```
Iter 0: query → retrieve → grade_sub_questions
  → Hasil: dapet sertifikat ✅, kegiatan ilmiah ❌ (kurang rinci)
  → Routing: rewrite_query

Iter 1: rewrite → generate_query → retrieve
  → Query baru: "6 partisipasi kegiatan ilmiah sidang final project" (lebih spesifik)
  → Kena section 3.8.1 yang berisi breakdown 2+2+2 LENGKAP
  → grade_sub_questions → "Sub-questions found: 2/2"
  → Routing: synthesize_answer → SUCCESS
```

**Mengapa section 3.8.1 tidak diretrieve di iterasi 1?**
- Di iterasi 1, query mengandung "8 sertifikat kompetensi" → similarity search condong ke section 2.11.3 (sertifikat) dan 3.8.1 (sertifikat asing)
- Bagian 3.8.1 yang berisi rincian 6 kegiatan ilmiah adalah **paragraf terakhir** dari section tersebut (tentang Foreign Student Competency Certification), sehingga embedding-nya kurang match dengan query awal
- Di iterasi 2, query spesifik ke "6 partisipasi kegiatan ilmiah" → relevansi embedding meningkat → section 3.8.1 masuk ke top-3

---

## 4. Routing & Iteration History (Verification)

### Routing Log Aktual

```
┌──────────┬──────────────────────────────┬──────────────────────────┐
│ Iterasi  │ Node                         │ Decision / Action        │
├──────────┼──────────────────────────────┼──────────────────────────┤
│ 0        │ grade_sub_questions          │ rewrite_query            │
│          │                              │ ("TIDAK — informasi      │
│          │                              │  tidak ditemukan")       │
├──────────┼──────────────────────────────┼──────────────────────────┤
│ 1        │ rewrite_query                │ generate_query           │
│          │                              │ (Self-correction 1/5)    │
├──────────┼──────────────────────────────┼──────────────────────────┤
│ 1        │ generate_query               │ retrieve → collect       │
├──────────┼──────────────────────────────┼──────────────────────────┤
│ 1        │ grade_sub_questions          │ synthesize_answer        │
│          │                              │ ("Sub-questions found:   │
│          │                              │  2/2")                   │
├──────────┼──────────────────────────────┼──────────────────────────┤
│ 1        │ synthesize_answer            │ End                      │
└──────────┴──────────────────────────────┴──────────────────────────┘
```

### Iteration History (dari output aktual)

```
Iterasi 0:
  Query: 8 sertifikat kompetensi 6 partisipasi kegiatan ilmiah syarat sidang final project
  Status: Incomplete (sub-questions: 1/2 terpenuhi)
  Reason: informasi kegiatan ilmiah tidak ditemukan secara lengkap

Iterasi 1:
  Query: 6 partisipasi kegiatan ilmiah wajib mahasiswa sidang final project Nusa Putra
  Status: Complete (sub-questions: 2/2 terpenuhi)
```

---

## 5. Verifikasi E2E (Playwright MCP)

### 5.1 Dropdown Label

```
✅ "8 sertifikat + 6 kegiatan ilmiah" → memicu pertanyaan idx 5
```

### 5.2 Execution Content

```
✅ Jawaban mengandung keywords:
   - "8 sertifikat"
   - "seminar"
   - "konferensi"  
   - "workshop"
```

### 5.3 Compare Mode

```
✅ Panel kiri (Baseline): menyebut "kuliah umum"
✅ Panel kanan (Agentic): tidak menyebut "kuliah umum", rinci 2+2+2
✅ Toggle Hide → Compare → berfungsi normal
```

### 5.4 Iteration History Display

```
✅ Menampilkan "Reason for rewrite: TIDAK — informasi tidak ditemukan" (alasan grader)
✅ Routing Log: grade_sub_questions → rewrite_query → generate_query → ... → synthesize_answer
```

---

## 6. Intisari

| Aspek | Baseline | Agentic |
|-------|----------|---------|
| **Strategi retrieval** | 1x retrieve, max 3 chunks | Iterative (max 5), rewrite query per iterasi |
| **Evaluasi konteks** | Tidak ada | `grade_sub_questions` mengecek per sub-pertanyaan |
| **Response terhadap missing info** | Menjawab parsial + hallucination | Rewrite query → retrieve ulang |
| **Context Recall** | 0,5000 | **1,0000** |
| **Answer Correctness** | 0,5784 | **0,7961** |
| **Jumlah iterasi** | 1 | 2 |

Self-correction bekerja bukan karena retrieve ulang, tapi karena **query di-rewrite** agar lebih spesifik ke aspek yang kurang, sehingga menjangkau dokumen yang terlewat di iterasi pertama.

---

*Sumber data: `results_FINAL.json`, `phase2_state.json`, verify scripts, dan output langsung sistem*
