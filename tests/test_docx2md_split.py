from skripsi2md.split import (BabChunk, filename_for, render_front_matter,
                              slugify, split_babs)
from skripsi2md.model import Block


def test_slugify():
    assert slugify("HASIL DAN PEMBAHASAN") == "hasil_dan_pembahasan"
    assert slugify("BAB I PENDAHULUAN") == "bab_i_pendahuluan"


def test_filename_for_bab():
    assert filename_for(4, "HASIL DAN PEMBAHASAN") == "bab4_hasil_dan_pembahasan.md"
    assert filename_for(0, "") == "bab0_pendahuluan_dokumen.md"


def test_split_by_level_one_heads():
    blocks = [
        Block("body", text="Abstrak di awal dokumen."),
        Block("heading", level=1, text="BAB I PENDAHULUAN"),
        Block("heading", level=2, text="1.1 Latar Belakang"),
        Block("body", text="Teks latar."),
        Block("heading", level=1, text="BAB II TINJAUAN PUSTAKA"),
        Block("heading", level=2, text="2.1 Teori"),
        Block("body", text="Teks teori."),
    ]
    chunks = split_babs(blocks, "fixture.docx")
    assert [c.bab for c in chunks] == [0, 1, 2]
    assert chunks[1].judul == "PENDAHULUAN"
    assert chunks[1].heading_levels == [1, 2]
    assert [b.kind for b in chunks[2].blocks[:1]] == ["heading"]


def test_counts_per_bab():
    blocks = [
        Block("heading", level=1, text="BAB I PENDAHULUAN"),
        Block("table", md="|a|b|"),
        Block("picture", image_uri="data:image/png;base64,AAAA"),
    ]
    chunks = split_babs(blocks, "x.docx")
    assert chunks[0].tabel == 1 and chunks[0].gambar == 1


def test_front_matter_keys_exact():
    chunk = BabChunk(bab=1, judul="PENDAHULUAN", filename="bab1_pendahuluan.md",
                     blocks=[], heading_levels=[1, 2], gambar=1, tabel=1)
    fm = render_front_matter(chunk, "skripsi-jeli-final.docx")
    for key in ["bab", "judul", "order", "sumber", "heading_levels", "gambar", "tabel"]:
        assert f"{key}:" in fm
    assert fm.splitlines()[0] == "---"