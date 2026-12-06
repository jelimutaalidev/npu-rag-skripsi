# Anti-AI Slop - Research Memory

> Catatan riset teknik anti-AI slop untuk prompt engineering
> Terakhir diperbarui: 2026-08-04

## Apa itu AI Slop?

AI slop adalah output generik yang dihasilkan AI saat prompt tidak spesifik. Model memberikan output "rata-rata" dari seluruh internet, sehingga hasilnya terlihat sama dan mudah dikenali.

**Ciri-ciri AI Slop:**
- **Teks:** Kata-kata buzzword: "transform", "leverage", "seamless", "robust", "cutting-edge", "delve", "tapestry", "revolutionize"
- **Visual:** Gradient ungu/biru, glassmorphism, efek kaca, font Inter default
- **Layout:** 3 kartu grid, rounded-2xl, purple gradient background
- **Struktur:** Kalimat em-dash berlebihan, generalitas ("many", "some", "often")

---

## 9 Lever Anti-Slop (Sailop.com, 2026)

Diuji 1.200 kali across Claude, GPT-5, Gemini (Q1 2026):

| # | Lever | Contoh Positif | Contoh Negatif | Uniqueness Gain |
|---|-------|----------------|----------------|-----------------|
| 1 | Non-default visual constraint | "Earthy palette: clay, ochre, bone" | "No blue" | High |
| 2 | Impose specific typography | "Pair Space Mono with Recoleta" | "Don't use Inter" | High |
| 3 | Specify exact hex colors | "#2d2d2d (charcoal), #E8833A (orange)" | "warna profesional" | High |
| 4 | Request rare visual artifacts | "Corner brackets, scan lines, mono metadata" | "Jangan jelek" | Very High |
| 5 | Ban common AI tell-words | List: "transform, leverage, seamless..." | "Jangan pakai kata AI" | Medium |
| 6 | Add voice direction | "Skeptical, technical, opinionated" | "Tulis yang bagus" | Medium |
| 7 | Include specific numbers | "0.7041 → 0.8507 (+20.82%)" | "tampilkan hasil" | High |
| 8 | Mandate 3+ rare artifacts | Combine: rotated labels + mono metadata + footnotes | - | Very High |
| 9 | Close with self-audit | "List 3 ways output could look AI-generated" | - | High |

---

## Teknik Spesifik per Kategori

### 1. Penulisan (Writing)

**Constraint Stacking:**
```
Weak: "Write a LinkedIn post about AI in HR."

Strong: "Write a LinkedIn post for HR directors at companies with 
50-500 employees. 120-150 words. Open with a specific number, not 
a generalization. One concrete example. No questions. No hashtags. 
No em-dashes. End with a flat statement, not a CTA."
```

**Negative Examples:**
```
Here is the kind of output I do NOT want:

"In today's competitive landscape, businesses must leverage 
AI to streamline operations and unlock new efficiencies."

That sentence is generic, uses banned words, and says nothing 
specific. Do not write anything that sounds like that.
```

**Structured Output:**
```
Output exactly four sentences:
1. A specific number or a specific claim.
2. A counter-observation that complicates the first sentence.
3. The reason this matters right now (one specific cause).
4. A flat statement of what the rest of the post will do.
```

### 2. Visual/Infographic (DALL-E/ChatGPT Image)

**Prompt Anti-Slop:**
```
Kamu adalah senior data visualization specialist untuk presentasi akademik.
Buatkan infographic untuk slide sidang skripsi.

## DATA Aktual (JANGAN DIUBAH)
| Metrik | Baseline | Agentic | Delta | % |
|--------|----------|---------|-------|---|
| Faithfulness | 0.7041 | 0.8507 | +0.1466 | +20.82% |

## SPESIFIKASI TEKNIS
- Aspect ratio: 16:9 landscape (1920x1080)
- Layout: 2 panel (kiri: bar chart, kanan: highlight cards)
- Warna: Charcoal background (#1E1E1E), teks putih (#FFFFFF)
- Bar chart: Baseline (#4A90D9), Agentic (#E8833A)
- Font: Inter atau Segoe UI

## YANG TIDAK BOLEH ADA
- Gradient ungu/biru
- Glassmorphism atau efek kaca
- Kata-kata AI: "transform", "leverage", "seamless"
- Decorative images yang tidak perlu
```

### 3. Voice Anchor

**Teknik:** Paste 2-3 contoh tulisan (100 kata masing-masing) ke prompt, lalu instruksikan model meniru ritme, panjang kalimat, dan vocab.

**Mengapa efektif:** Model belajar dari contoh konkret, bukan deskripsi abstrak.

---

## Warna yang Harus Dihindari (AI Signature)

| Warna | Kenapa Slop | Alternatif |
|-------|-------------|------------|
| Purple-cyan gradient | Default AI sejak 2023 | Charcoal (#1E1E1E) + Earth tones |
| Glassmorphism | Overused di tech Slop | Flat design, solid colors |
| Tailwind blue (#3B82F6) | Terlalu umum | Specific hex: #4A90D9 |
| Inter font | Default everywhere | Space Mono, Recoleta, Segoe UI |

---

## Self-Audit Checklist

Setelah generate output, jalankan audit ini:

```
1. List 3 ways the output could still look AI-generated.
2. For each, propose a concrete fix (specific change).
3. Apply all 3 fixes.
4. Return the revised output with one-line note per fix.
```

**Hasil testing:** 2/3 kasus, output setelah audit secara material lebih baik. 1/4 kasus, model menemukan issue yang terlewat.

---

## Infographic Best Practices (Academic)

### Data Visualization Principles (Edward Tufte)
- Hapus gridlines yang tidak perlu
- Label chart langsung (bukan hanya legend)
- Konsisten skala
- Hindari 3D chart yang mendistorsi data
- Highlight hanya data yang mendukung kesimpulan

### Slide Design (Thesis Defense)
| Elemen | Best Practice | Common Mistake |
|--------|---------------|----------------|
| Judul | Jelas, singkat | Panjang, vague |
| Teks | 5-6 bullet max | Paragraph dari skripsi |
| Chart | Highlight temuan + label | Raw statistical output |
| Font | Sans-serif, 20-24pt min | Font kecil/dekoratif |
| Warna | Konsisten, high contrast | Terlalu banyak warna |
| Layout | Spacing seimbang | Crowded, sedikit spacing |

### Mayer's Cognitive Theory
- Orang memproses visual dan verbal melalui channel terpisah
- Gunakan visual sebagai cognitive aid, bukan dekorasi
- Jangan overload teks + penjelasan verbal

---

## Prompt Template Universal Anti-Slop

```
[ROLE]: Kamu adalah [spesialis] untuk [konteks spesifik].

[DATA]: [Angka aktual, JANGAN DIUBAH]

[SPESIFIKASI]:
- [Constraint 1: format/dimensi]
- [Constraint 2: warna dengan hex]
- [Constraint 3: font spesifik]
- [Constraint 4: layout]
- [Constraint 5: audience]

[YANG HARUS ADA]:
1. [Elemen wajib 1]
2. [Elemen wajib 2]
3. [Elemen wajib 3]

[YANG TIDAK BOLEH ADA]:
- [Larangan 1: spesifik]
- [Larangan 2: spesifik]
- [Kata AI yang dilarang: list]

[SELF-AUDIT]:
Setelah generate, cek:
1. Apakah semua angka sesuai data?
2. Apakah ada elemen AI slop?
3. Apakah teks terbaca jelas?
```

---

## Sumber Riset

| Sumber | Tanggal | Topik |
|--------|---------|-------|
| Sailop.com | Apr 2026 | 9 Lever Anti-Slop (1.200 tests) |
| AntiSlop.io | Mar 2026 | AI Writing Prompts |
| OpenAI Docs | 2026 | DALL-E 3 Prompt Guide |
| Visme.co | Jun 2026 | Infographic Best Practices |
| Nature.com | Jul 2026 | AI Image Mistakes in Science |
| CMU Library | 2026 | Thesis Defense Slides Design |
| Mayer (2009) | - | Cognitive Theory of Multimedia Learning |
| Tufte (2001) | - | Visual Display of Quantitative Information |

---

## Contoh Prompt yang Sudah Diverifikasi

### Untuk Hasil RAGAS (Sidang)
Lihat file: `verify/PROMPT-RAGAS-ANTISLOP.md` (belum dibuat)

### Untuk Pipeline Data
Lihat file: `verify/PROMPT-PIPELINE-ANTISLOP.md` (belum dibuat)

---

*File ini diupdate setiap kali ada riset baru tentang anti-AI slop.*
