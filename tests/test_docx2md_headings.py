from skripsi2md.headings import classify_headings
from skripsi2md.model import Block, ConvertedDoc


def _conv(blocks):
    return ConvertedDoc(blocks=blocks)


def test_numbered_heading_kept():
    blocks, warns = classify_headings(_conv([Block("heading", level=1, text="BAB I PENDAHULUAN")]))
    assert blocks[0].kind == "heading" and blocks[0].level == 1
    assert warns == []


def test_long_body_misstyled_as_heading_demoted():
    long = "x" * 120 + "."
    blocks, warns = classify_headings(_conv([Block("heading", level=1, text=long)]))
    assert blocks[0].kind == "body"
    assert warns[0]["jenis"] == "demote"


def test_short_unstyled_bab_promoted():
    blocks, warns = classify_headings(_conv([Block("body", text="BAB III METODOLOGI")]))
    assert blocks[0].kind == "heading" and blocks[0].level == 1
    assert warns[0]["jenis"] == "promote"


def test_numbered_section_promoted_to_level_2():
    blocks, _ = classify_headings(_conv([Block("body", text="3.1 Desain Penelitian")]))
    assert blocks[0].kind == "heading" and blocks[0].level == 2


def test_year_like_number_not_promoted():
    blocks, warns = classify_headings(_conv([Block("body", text="2024 adalah tahun pelaksanaan")]))
    assert blocks[0].kind == "body"
    assert warns == []


def test_sentence_with_period_not_promoted():
    blocks, warns = classify_headings(_conv([Block("body", text="1.2 Hasil pengujian berjalan baik.")]))
    assert blocks[0].kind == "body"
    assert warns == []


def test_front_matter_heading_kept():
    blocks, warns = classify_headings(_conv([Block("heading", level=1, text="DAFTAR PUSTAKA")]))
    assert blocks[0].kind == "heading" and warns == []