"""Build a synthetic skripsi-like DOCX for pipeline tests (python-docx + PIL)."""
from pathlib import Path
from docx import Document
from docx.shared import Inches
from PIL import Image

LONG_BODY = (
    "Ini paragraf panjang yang salah ter-style sebagai heading satu. "
    "Konteksnya berisi kalimat penjelasan yang berlanjut dan berakhir "
    "dengan titik, sehingga jelas bukan judul bagian."
)


def build_fixture_docx(path: Path) -> Path:
    doc = Document()
    # pre-BAB content (abstrak-like)
    doc.add_heading("ABSTRAK", level=1)
    doc.add_paragraph("Ini ringkasan dokumen sebelum bab pertama.")
    # BAB I
    doc.add_heading("BAB I PENDAHULUAN", level=1)
    doc.add_heading("1.1 Latar Belakang", level=2)
    doc.add_paragraph("Ini teks latar belakang dengan angka 2024 dan kalimat biasa.")
    doc.add_heading("1.2 Rumusan Masalah", level=2)
    doc.add_paragraph("Hasil evaluasi tercantum pada tabel berikut:")
    table = doc.add_table(rows=3, cols=2)
    table.cell(0, 0).text = "Metrik"
    table.cell(0, 1).text = "Nilai"
    table.cell(1, 0).text = "Faithfulness"
    table.cell(1, 1).text = "0.95"
    table.cell(2, 0).text = "Answer relevancy"
    table.cell(2, 1).text = "0.90"
    # BAB II (includes picture + caption + misstyled heading + promote targets)
    doc.add_heading("BAB II TINJAUAN PUSTAKA", level=1)
    doc.add_heading("2.1 Teori", level=2)
    doc.add_paragraph("Gambar arsitektur di bawah ini:")
    img_path = path.with_name("pic.png")
    Image.new("RGB", (60, 40), color=(200, 60, 60)).save(img_path)
    doc.add_picture(str(img_path), width=Inches(1.5))
    doc.add_paragraph("Gambar 2.1 Arsitektur Sistem yang Diusulkan")
    doc.add_paragraph("Formula: \\frac{a}{b} di sini.")
    p = doc.add_paragraph(LONG_BODY)
    p.style = doc.styles["Heading 1"]
    doc.add_paragraph("BAB III METODOLOGI")
    doc.add_paragraph("3.1 Desain Penelitian")
    doc.add_paragraph("Tahapan penelitian dijelaskan secara singkat.")
    doc.save(str(path))
    return path