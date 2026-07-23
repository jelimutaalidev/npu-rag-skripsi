# Prompt untuk Gemini AI — Membuat Tabel 4.4

---

## File yang Harus Di-Upload ke Gemini

Upload file berikut ke Gemini (atau paste isinya):

1. **`docs/final_tabel_4_4.md`** — isi tabel + teks analisis
2. **`docs/final_lampiran_a.md`** — data lengkap jawaban + metrik
3. **`docs/placement_guide.md`** — panduan penempatan di skripsi

---

## Prompt

```
Saya sedang menyusun skripsi tentang RAG (Retrieval-Augmented Generation). Saya butuh bantuan untuk membuat Tabel 4.4 yang rapi dan profesional dalam format yang bisa langsung di-copy paste ke Microsoft Word.

Berikut data yang sudah saya siapkan:

## Data Tabel 4.4

| No | Kueri | Kategori | GT (Ringkas) | Jawaban Baseline | Jawaban Agentic | Analisis |
|----|-------|----------|-------------|-----------------|----------------|----------|
| 1 | Apa nama divisi di Universitas Nusa Putra yang memiliki fungsi untuk mengembangkan kurikulum program studi setiap lima tahun sekali? | S1 (Single-hop) | Curriculum Development Unit (CDU) | Curriculum Development Unit ✓ | Curriculum Development Unit ✓ (lebih lengkap, menyebut "setiap lima tahun sekali") | Keduanya benar. Agentic lebih lengkap. Kueri sederhana tidak membutuhkan self-correction. |
| 2 | Apa saja rincian spesifik dari 8 sertifikat kompetensi dan 6 partisipasi kegiatan ilmiah yang diwajibkan sebagai syarat mutlak agar mahasiswa dapat mengikuti Sidang Final Project? | S2 (Multi-hop Intra-section) | 4 sertifikat umum + 4 prodi. 6 kegiatan: 2 seminar, 2 konferensi, 2 workshop. | 8 sertifikat: ✓. 6 kegiatan: GAGAL — "rincian spesifik mengenai enam (6) partisipasi kegiatan ilmiah yang wajib tidak tercantum secara lengkap." | 8 sertifikat: ✓. 6 kegiatan: ✓ lengkap — 2 seminar, 2 konferensi, 2 workshop dengan rincian masing-masing. | Baseline hanya menarik chunk soal sertifikat, melewatkan chunk soal kegiatan ilmiah. Agentic berhasil via iterasi ke-2. |
| 3 | Apabila seorang mahasiswa alih jenjang dari D3 ke S1 ingin mengikuti Study Completion Program (SCP) MBKM Mandiri jalur Internship, berapa tahun minimal ia wajib berkuliah di kampus ini dan berapa total konversi SKS maksimal yang akan ia dapatkan dari SCP tersebut? | S3 (Multi-hop Cross-section) | Minimal 2 tahun (4 semester). Total SKS konversi maksimal 30 SKS. | 1 tahun (✗ salah). 30 SKS (✓). Faithfulness: 0,5714. | 2 tahun (4 semester) ✓. 30 SKS ✓. Faithfulness: 1,0000. | Baseline salah menghitung durasi. Agentic menarik chunk section 2.5 (alih jenjang) yang menyebut "2 tahun" secara eksplisit. |

## Keterangan

- S1 = Single-hop (Faktual Sederhana): jawaban langsung ditemukan dalam satu chunk
- S2 = Multi-hop Intra-section: butuh dua fakta dari satu bagian/bab yang sama
- S3 = Multi-hop Cross-section: butuh fakta dari bagian/bab yang berbeda
- GT = Ground Truth (jawaban referensi)
- ✓ = benar, ✗ = salah

## Yang Saya Minta

1. Buat tabel dalam format yang bisa langsung di-copy paste ke Microsoft Word
2. Gunakan format tabel profesional (header bold, baris bergantian warna jika memungkinkan)
3. Pastikan semua teks terbaca dengan jelas (jangan terlalu kecil)
4. Jika terlalu lebar, bisa dipecah menjadi 2 tabel:
   - Tabel 4.4a: No, Kueri, Kategori, GT
   - Tabel 4.4b: No, Jawaban Baseline, Jawaban Agentic, Analisis
5. Sertakan caption tabel: "Tabel 4.4 Contoh Perbandingan Respons Sistem pada Tiga Kueri Evaluasi"

## Teks Pengantar (sebelum tabel)

Sebagai ilustrasi konkret kinerja kedua sistem, Tabel 4.4 menyajikan perbandingan respons pada tiga kueri evaluasi yang mewakili skenario berbeda: kueri single-hop faktual sederhana (No. 1), kueri multi-hop intra-section dengan dua topik informasi (No. 2), dan kueri multi-hop lintas-section (No. 3). Klasifikasi kueri mengacu pada taksonomi yang diuraikan pada Sub-bab 3.4. Jawaban lengkap ketiga kueri tersebut disajikan pada Lampiran A.

## Teks Analisis (sesudah tabel)

Tabel 4.4 menunjukkan bahwa mekanisme self-correction memberikan kontribusi paling signifikan pada kueri dengan kompleksitas tinggi. Pada kueri No. 3 (S3), baseline menghasilkan jawaban yang secara faktual salah pada satu aspek (durasi minimal 1 tahun, bukan 2 tahun), sementara agentic berhasil mengoreksi diri dan menghasilkan jawaban yang benar pada kedua aspek. Pada kueri No. 2 (S2), kedua sistem menghasilkan jawaban yang benar secara parsial — namun hanya agentic yang berhasil menarik informasi lengkap tentang 6 kegiatan ilmiah melalui iterasi tambahan. Fenomena ini mengkonfirmasi bahwa iterative retrieval bukan sekadar meningkatkan kuantitas dokumen yang ditarik, tetapi juga memperluas cakupan topik yang tercakup dalam jawaban akhir.
```

---

## Catatan

- Prompt ini dirancang untuk **Gemini AI** (Google)
- Upload ketiga file sekaligus agar Gemini punya konteks lengkap
- Jika Gemini tidak bisa membuat tabel langsung, minta dalam format Markdown yang bisa di-convert ke Word
