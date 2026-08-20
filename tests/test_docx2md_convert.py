from pathlib import Path

import pytest

from skripsi2md.convert import convert_docx
from skripsi2md.model import Block, ConvertedDoc


class FakeImage:
    def __init__(self, uri):
        self.uri = uri


class FakeSection:
    def __init__(self, level, text):
        self.level = level
        self.text = text


class FakeText:
    def __init__(self, text):
        self.text = text


class FakePicture:
    def __init__(self, uri):
        self.image = FakeImage(uri)


class FakeDoc:
    def iterate_items(self):
        yield FakeSection(1, "BAB I PENDAHULUAN"), 0
        yield FakeText("Teks biasa."), 0
        yield FakePicture("data:image/png;base64,AAAA"), 0

    def export_to_dict(self):
        return {"pictures": []}


class FakeConverter:
    def convert(self, path):
        return FakeResult(FakeDoc())


class FakeResult:
    def __init__(self, document):
        self.document = document


def test_convert_maps_items_to_ordered_blocks(monkeypatch):
    from skripsi2md import convert as convert_mod

    monkeypatch.setattr(convert_mod, "_DocumentConverter", FakeConverter)
    result = convert_docx(Path("x.docx"))
    kinds = [b.kind for b in result.blocks]
    assert kinds == ["heading", "body", "picture"]
    assert result.blocks[0].level == 1
    assert result.blocks[2].image_uri.startswith("data:image/png")


@pytest.mark.integration
def test_convert_real_docx_ordering_and_counts(tmp_path):
    from tests.fixtures import build_fixture_docx

    docx = build_fixture_docx(tmp_path / "fix.docx")
    conv = convert_docx(docx)
    kinds = [b.kind for b in conv.blocks]
    assert kinds.count("heading") >= 6
    assert kinds.count("table") == 1
    assert kinds.count("picture") == 1
    assert conv.tables_count == 1
    assert conv.pictures_count == 1
    pic = next(b for b in conv.blocks if b.kind == "picture")
    assert pic.image_uri.startswith("data:image/png;base64,")
    heading_texts = [b.text for b in conv.blocks if b.kind == "heading"]
    assert heading_texts[0] == "ABSTRAK"
    assert any("BAB I" in t for t in heading_texts)
