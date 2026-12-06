# Chunking Simulation Report — Trade-off Analysis

## Methods

1. **Reconstructed full markdown** (~374K chars) dari 518 chunk ChromaDB yang ada
2. **Simulasi 3 konfigurasi** dengan `MarkdownHeaderTextSplitter` + `RecursiveCharacterTextSplitter`
3. **Analisis dampak** pada 18 section yang memiliki multiple `###` sub-headings

---

## Hasil Simulasi

### Konfigurasi yang Dibandingkan

| Config | Headers to split | chunk_size | overlap |
|--------|:---:|:---:|:---:|
| **CURRENT** | H1 + H2 + H3 | 1000 | 200 |
| **OPT A** (hapus ###) | H1 + H2 | 1000 | 200 |
| **OPT B** (perbesar) | H1 + H2 + H3 | 2000 | 400 |

### Perbandingan Kuantitatif

| Metric | CURRENT | OPT A | OPT B |
|--------|:---:|:---:|:---:|
| Header docs (after markdown split) | 220 | **167** (↓24%) | 220 |
| **Total chunks final** | **524** | **517** (↓1%) | **314** (↓40%) |
| Mean chunk size | 710 chars | 732 chars | **1194 chars** |
| Max chunk size | 999 chars | 999 chars | 1999 chars |
| Min chunk size | 25 chars | 25 chars | 25 chars |
| **Chunks <300 chars (orphan risk)** | **42** | **33** (↓21%) | **25** (↓40%) |

---

## Analisis Dampak per Section dengan ### Sub-headings

### 1. Section 2.2.1 TYPICAL TYPES OF CLASSES (ROOT CAUSE)

| Config | Header docs covering | Chunks final | Intro menyatu? | 3 nama kelas dalam 1 chunk? |
|--------|:---:|:---:|:---:|:---:|
| CURRENT | 3 (intro, reguler, blended) + intl terpisah | 5 | ❌ (216 chars sendiri) | ❌ |
| OPT A | **1** (semua kecuali internasional = 3028 chars) | 4 | ✅ | ❌* |
| OPT B | 3 (sama seperti current) | 4 | ❌ | ❌ |

*\*OPT A: Intro + reguler + awal blended dalam 1 header doc (3028 chars), tapi RecursiveCharacterTextSplitter tetap memecah jadi 3 chunk (~1000 chars each). Internasional tetap terpisah karena di ## level berbeda.*

**Penyebab utama**: Section 2.2.1.3 INTERNATIONAL CLASS ada di level `##` yang berbeda (bukan sub-heading `###` dari 2.2.1). Ini berasal dari struktur dokumen sumber hasil LlamaParse, bukan dari chunking.

### 2. Section 2.2.6 WEIGHT OF COURSE (intro 210 chars — SAMA RENTAN)

| Config | Header docs | Chunks final | Intro menyatu? |
|--------|:---:|:---:|:---:|
| CURRENT | 7 (terpisah-pisah) | 7 | ❌ (210 chars sendiri) |
| OPT A | **lebih sedikit** (### dihapus) | 5 | ✅ |
| OPT B | 7 | 7 | ❌ |

**Dampak**: OPT A memperbaiki section ini — intro menyatu dengan sub-bagian. OPT B tidak membantu karena ### masih memisah.

### 3. Section 6.2 PROGRAM IMPELEMENTATION (intro 253 chars — RENTAN)

| Config | Intro menyatu? |
|--------|:---:|
| CURRENT | ❌ (253 chars sendiri) |
| OPT A | ✅ |
| OPT B | ❌ |

### 4. Section KOMPETENSI DAN KEGIATAN ILMIAH > KELULUSAN (intro 644 chars — CUKUP)

| Config | Intro menyatu? |
|--------|:---:|
| CURRENT | ⚠️ (644 chars — lumayan, masih bisa berdiri sendiri) |
| OPT A | ✅ |
| OPT B | ⚠️ |

### 5. Section 2.2.8 VALUE IMPROVEMENT > MASA STUDI (intro 2084 chars — AMAN)

| Config | Intro menyatu? |
|--------|:---:|
| CURRENT | ✅ (2084 chars — substantial) |
| OPT A | ✅ |
| OPT B | ✅ |

### 6. Section PERATURAN BAGI MAHASISWA ASING > 3.3 INTERNATIONAL CLASS (intro 541 chars — CUKUP)

| Config | Intro menyatu? |
|--------|:---:|
| CURRENT | ✅ (541 chars) |
| OPT A | ✅ |
| OPT B | ✅ |

### 7-8. Sections DENGAN INTRO 0 chars (3.10, 2.1.7, 2.9.2, 2.5, 4.3)

- Tidak ada intro yang hilang (memang tidak ada intro)
- ### split tidak berdampak negatif
- Opsi A dan B sama saja

---

## Risiko Mencampur Topik Tidak Berhubungan

### OPT A: Risiko RENDAH-SEDANG

Top-3 chunk terbesar (OPT A):
| Chunk | Ukuran | Header 2 | Risiko campur aduk |
|-------|:---:|----------|:---:|
| #512 | 999 chars | EVALUASI DAN KEBERLANJUTAN | RENDAH — masih 1 section |
| #434 | 998 chars | UNSUR ORGANISASI MAHASISWA | RENDAH — masih 1 section |
| #19 | 998 chars | TABLE OF CONTENTS | RENDAH — daftar isi |

Semua masih dalam 1 section yang sama. Karena `chunk_size=1000`, tidak ada chunk yang kelewat besar.

### OPT B: Risiko SEDANG

Top-3 chunk terbesar (OPT B):
| Chunk | Ukuran | Header 2 > Header 3 | Risiko campur aduk |
|-------|:---:|----------|:---:|
| #85 | **1999 chars** | LEARNING MODEL > OFFLINE LEARNING | RENDAH — 1 topik spesifik |
| #250 | **1994 chars** | FASILITAS/SARANA DAN PRASARANA | RENDAH — 1 topik |
| #264 | **1993 chars** | UNSUR ORGANISASI MAHASISWA | SEDANG — mencakup banyak sub-unit organisasi |

**Temuan**: Chunk #264 (1993 chars) mencakup beberapa sub-section UKM (Student Activity Units) yang berbeda dalam 1 chunk. Ini bisa mencampur deskripsi berbagai UKM yang tidak berhubungan langsung. Namun secara umum, dengan `chunk_size=2000`, masih jarang ada 1 chunk yang mencakup >1 topik besar.

---

## Ringkasan Trade-off

### Opsi A: Hapus ### dari header split

| Kelebihan | Kekurangan |
|-----------|------------|
| ✅ Intro pendek menyatu dengan konten sub-section (fix 3+ section) | ❌ Hilang metadata sub-heading (source attribution jadi kurang granular) |
| ✅ Jumlah header docs turun 24% (lebih sedikit fragmentasi) | ❌ Tidak fix section 2.2.1 sepenuhnya (karena internasional di ## level berbeda) |
| ✅ Orphan chunks turun 21% | ❌ Masih ada 33 orphan chunks (dari bagian bilingual yang sangat pendek) |
| ✅ Topik tidak tercampur (chunk size tetap ≤999) | |
| ✅ Zero risk — tidak perlu download ulang model embedding | |

### Opsi B: Naikkan chunk_size ke 2000 (keep ###)

| Kelebihan | Kekurangan |
|-----------|------------|
| ✅ Total chunks turun 40% (dari 524 ke 314) | ❌ Ada chunk 1999 chars besar yang bisa mencampur sub-sub-section |
| ✅ Orphan chunks turun 40% | ❌ Tidak fix orphan intro sections — ### masih memisah |
| ✅ Metadata sub-heading tetap terjaga | ❌ Perlu re-embed semua chunk (biaya API lebih besar) |
| ✅ Section 2.2.1 blended class dalam 1-2 chunks (vs 3) | ❌ Section 2.2.6 WEIGHT OF COURSE tetap bermasalah |

### Opsi C (Hibrida — Rekomendasi): Hapus ### + chunk_size=1500

| Kelebihan | Kekurangan |
|-----------|------------|
| ✅ Fix orphan intro sections | ❌ Hilang metadata sub-heading |
| ✅ Chunk size 1500 memberi konteks lebih banyak tanpa mencampur topik | ❌ Perlu re-embed |
| ✅ Orphan chunks turun signifikan | |
| ✅ Tidak ada chunk >1500 chars → risiko campur aduk minimal | |

---

## Kesimpulan

1. **TIDAK ADA opsi chunking yang bisa membuat ketiga nama kelas (Reguler, Blended, Internasional) dalam 1 chunk** — karena di dokumen sumber, International Class adalah `##` level yang terpisah dari `## 2.2.1 TYPICAL TYPES OF CLASSES`.

2. **Opsi A (hapus ###)** paling aman dan langsung: hanya perlu rebuild ChromaDB tanpa perlu download ulang model embedding. Memperbaiki 3+ section dengan orphan intros tanpa risiko mencampur topik.

3. **Opsi B (chunk_size=2000)** lebih drastis: mengurangi jumlah chunk 40% tapi perlu re-embed 314 chunk dengan biaya HuggingFace API. Tidak memperbaiki orphan intros.

4. **Rekomendasi: Opsi A** (hapus ### dari `headers_to_split_on`). Jika setelah itu evaluasi masih menunjukkan masalah, lanjutkan ke Opsi C (Opsi A + chunk_size=1500).

5. **Batasan fundamental**: Section 2.2.1.3 INTERNATIONAL CLASS ada di level `##` terpisah di dokumen sumber. Ini bukan fixable dengan chunking saja — perlu penyesuaian prompt agent untuk menggabungkan informasi dari multiple chunks, dan/atau memperbaiki parsing LlamaParse agar International Class menjadi ### sub-heading yang benar.
