import zipfile
from pathlib import Path
from tests.fixtures import build_fixture_docx


def test_fixture_builds(tmp_path: Path):
    docx = build_fixture_docx(tmp_path / "fixture.docx")
    assert docx.exists() and docx.stat().st_size > 1000


def test_fixture_zip_counts(tmp_path: Path):
    docx = build_fixture_docx(tmp_path / "fixture.docx")
    with zipfile.ZipFile(docx) as z:
        xml = z.read("word/document.xml").decode("utf-8")
        media = [n for n in z.namelist() if n.startswith("word/media/")]
    assert xml.count("<w:tbl>") == 1
    assert len(media) == 1