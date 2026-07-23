# Tabel 4.4 — Ringkas (untuk BAB IV)

---

**Tabel 4.4 Contoh Perbandingan Respons Sistem pada Tiga Kueri Evaluasi**

| No | Kueri (Ringkas) | GT (Ringkas) | Jawaban Baseline | Jawaban Agentic | Analisis |
|----|----------------|-------------|-----------------|----------------|----------|
| 1 | Nama divisi yang mengembangkan kurikulum program studi setiap lima tahun sekali | Curriculum Development Unit (CDU) | **Curriculum Development Unit** ✓ | **Curriculum Development Unit** ✓ (lebih lengkap, menyebut "setiap lima tahun sekali") | Keduanya benar. Agentic lebih lengkap. Kueri S1 sederhana tidak membutuhkan self-correction. |
| 2 | Rincian 8 sertifikat kompetensi dan 6 partisipasi kegiatan ilmiah sebagai syarat Sidang Final Project | 4 sertifikat umum + 4 prodi. 6 kegiatan: 2 seminar, 2 konferensi, 2 workshop. | 8 sertifikat: ✓ (lengkap). 6 kegiatan: **GAGAL** — "rincian spesifik mengenai enam (6) partisipasi kegiatan ilmiah yang wajib tidak tercantum secara lengkap dalam konteks yang diberikan." | 8 sertifikat: ✓. 6 kegiatan: **✓ lengkap** — 2 seminar (1 dalam prodi, 1 luar prodi), 2 konferensi (1 linier, 1 luar keilmuan), 2 workshop (1 dalam prodi, 1 luar prodi). | Baseline hanya menarik chunk soal sertifikat, melewatkan chunk soal kegiatan ilmiah. Agentic berhasil via iterasi ke-2. |
| 3 | Tahun minimal kuliah dan total SKS konversi maksimal SCP MBKM Mandiri jalur Internship untuk mahasiswa alih jenjang D3→S1 | Minimal 2 tahun (4 semester). Total SKS konversi maksimal 30 SKS. | **1 tahun** (✗ salah — seharusnya 2 tahun). 30 SKS (✓). Faithfulness: 0,5714. | **2 tahun (4 semester)** ✓. **30 SKS** ✓. Faithfulness: 1,0000. | Baseline salah menghitung durasi. Agentic menarik chunk section 2.5 (alih jenjang) yang menyebut "2 tahun" secara eksplisit. |

---

**Teks pengantar:**

> Sebagai ilustrasi konkret kinerja kedua sistem, Tabel 4.4 menyajikan perbandingan respons pada tiga kueri evaluasi yang mewakili skenario berbeda: kueri S1 sederhana (No. 1), kueri S2 multi-hop intra-section dengan dua topik informasi (No. 2), dan kueri S3 multi-hop lintas-section (No. 3). Jawaban lengkap ketiga kueri tersebut disajikan pada Lampiran A.

**Teks analisis:**

> Tabel 4.4 menunjukkan bahwa mekanisme self-correction memberikan kontribusi paling signifikan pada kueri dengan kompleksitas tinggi. Pada kueri No. 3 (S3), baseline menghasilkan jawaban yang secara faktual salah pada satu aspek (durasi minimal 1 tahun, bukan 2 tahun), sementara agentic berhasil mengoreksi diri dan menghasilkan jawaban yang benar pada kedua aspek. Pada kueri No. 2 (S2), kedua sistem menghasilkan jawaban yang benar secara parsial — namun hanya agentic yang berhasil menarik informasi lengkap tentang 6 kegiatan ilmiah melalui iterasi tambahan. Fenomena ini mengkonfirmasi bahwa iterative retrieval bukan sekadar meningkatkan kuantitas dokumen yang ditarik, tetapi juga memperluas cakupan topik yang tercakup dalam jawaban akhir.
