# DOCX Skripsi → Markdown Pipeline (Docling) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Convert `skripsi-jeli-final.docx` into token-efficient per-BAB Markdown files (`skripsi-md/`) with valid tables, extracted images + captions, LaTeX formulas, front-matter metadata, manifest, and a conversion report — ready to be loaded as read-only context by OpenCode sub-agents.

**Architecture:** A small Python package `skripsi2md/` in the worktree. `convert.py` is the ONLY module that imports docling; it maps docling items into plain dataclasses (`model.py`) so all other modules (headings, split, images, verify, manifest, report) are testable without importing docling/torch. `headings.py` applies style-first classification with text-pattern fallback (promote/demote) to heal misstyled headings. Pipeline is CLI-driven (`python -m skripsi2md`), idempotent (output dir cleared per run), and writes warnings to `manifest.json` + `conversion_report.md`.

**Tech Stack:** Python 3 (env `D:\Jeli\myenv\Scripts\python.exe`), docling 2.120.3 (already installed — do NOT pip install), python-docx (already installed, fixture generation only), pytest, PIL/pillow (fixture picture). No LangChain imports anywhere in this package.

## Global Constraints

- Python executable: `D:\Jeli\myenv\Scripts\python.exe` (never `venv/`).
- Workdir for ALL commands: `D:\Jeli\npu-rag-skripsi\.worktrees\fix-grade-sub-questions`.
- docling 2.120.3 is ALREADY installed in `D:\Jeli\myenv` — no install step. Verify with `python -c "import docling; print(docling.__version__)"` if in doubt.
- NEVER run `pytest tests/` (whole folder) — langsmith plugin HANGs. Always explicit file list, e.g. `pytest tests/test_docx2md_headings.py -q`.
- Source DOCX lives in the MAIN repo: `D:\Jeli\npu-rag-skripsi\skripsi-jeli-final.docx` (NOT in the worktree).
- Output dir: `skripsi-md/` in the worktree; must be added to `.gitignore`.
- `skripsi2md/` must never import langchain/langgraph — no LANGSMITH/LANGCHAIN_TRACING env vars needed.
- Heading target levels (spec req 2): BAB → `#`, sub-bab → `##`, sub-sub-bab → `###`.
- Front-matter YAML keys (exact): `bab`, `judul`, `order`, `sumber`, `heading_levels`, `gambar`, `tabel`.
- Commit message style follows repo: `feat:`, `test:`, `docs:` prefixes.

## File Structure

| File | Responsibility |
|---|---|
| `skripsi2md/__init__.py` | `__version__ = "0.1.0"` |
| `skripsi2md/model.py` | Plain dataclasses: `Block(kind, level, text, md, image_uri, image_mime)`, `ConvertedDoc(blocks, tables_count, pictures_count)` |
| `skripsi2md/convert.py` | ONLY docling-touching module: docx → `ConvertedDoc` (ordered blocks via `doc.iterate_items()`) |
| `skripsi2md/headings.py` | Classification: style level + promote/demote fallback + warnings |
| `skripsi2md/split.py` | Per-BAB chunking, slug filenames, front-matter YAML |
| `skripsi2md/images.py` | Decode base64 picture URIs → `images/`, caption enrich, placeholder replacement |
| `skripsi2md/verify.py` | zipfile cross-check: `w:tbl` count, `word/media/` count vs docling output |
| `skripsi2md/manifest.py` | `manifest.json` + `json/docling_full.json` (full `export_to_dict()`) |
| `skripsi2md/report.py` | `conversion_report.md` checklist + warnings; exit code logic |
| `skripsi2md/cli.py` | argparse: `--input`, `--out` (default `skripsi-md/`), `--force`; orchestration |
| `skripsi2md/__main__.py` | `python -m skripsi2md` entry → `cli.main()` |
| `tests/fixtures.py` | `build_fixture_docx(path)` — synthetic skripsi-like DOCX via python-docx |
| `tests/test_docx2md_*.py` | Unit tests (no docling import) + `integration`-marked tests (real docling) |

---

### Task 1: Package skeleton + fixture builder

**Files:**
- Create: `skripsi2md/__init__.py`, `tests/fixtures.py`, `tests/test_docx2md_fixture.py`
- Modify: `.gitignore` (append `skripsi-md/`)

**Interfaces:**
- Produces: `build_fixture_docx(path: Path) -> Path` — used by every integration test and Task 8.

- [ ] **Step 1: Write the failing test**

`tests/test_docx2md_fixture.py`:

```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `D:\Jeli\myenv\Scripts\python.exe -m pytest tests/test_docx2md_fixture.py -q`
Expected: FAIL — `ModuleNotFoundError: tests.fixtures` (fixture file missing).

- [ ] **Step 3: Write minimal implementation**

`tests/fixtures.py`:

```python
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
```

`skripsi2md/__init__.py`:

```python
__version__ = "0.1.0"
```

`.gitignore` — append:

```
skripsi-md/
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `D:\Jeli\myenv\Scripts\python.exe -m pytest tests/test_docx2md_fixture.py -q`
Expected: 2 PASS.

- [ ] **Step 5: Commit**

```bash
git add skripsi2md/__init__.py tests/fixtures.py tests/test_docx2md_fixture.py .gitignore
git commit -m "test: add fixture DOCX builder and package skeleton for docx2md pipeline"
```

---

### Task 2: Plain model + docling converter

**Files:**
- Create: `skripsi2md/model.py`, `skripsi2md/convert.py`, `tests/test_docx2md_convert.py`

**Interfaces:**
- Consumes: `build_fixture_docx` (Task 1).
- Produces:
  - `Block(kind: str, level: int | None = None, text: str | None = None, md: str | None = None, image_uri: str | None = None, image_mime: str | None = None)` — `kind` ∈ `{"heading","body","table","picture"}`.
  - `ConvertedDoc(blocks: list[Block], tables_count: int, pictures_count: int)`.
  - `convert_docx(path: Path) -> ConvertedDoc` — ordered blocks via `doc.iterate_items()`.

- [ ] **Step 1: Write the failing unit test (no docling import)**

`tests/test_docx2md_convert.py`:

```python
from pathlib import Path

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
```

- [ ] **Step 2: Run unit test to verify it fails**

Run: `D:\Jeli\myenv\Scripts\python.exe -m pytest tests/test_docx2md_convert.py::test_convert_maps_items_to_ordered_blocks -q`
Expected: FAIL — `ModuleNotFoundError: skripsi2md.convert`.

- [ ] **Step 3: Write minimal implementation**

`skripsi2md/model.py`:

```python
from dataclasses import dataclass, field


@dataclass
class Block:
    kind: str  # heading | body | table | picture
    level: int | None = None
    text: str | None = None
    md: str | None = None
    image_uri: str | None = None
    image_mime: str | None = None


@dataclass
class ConvertedDoc:
    blocks: list[Block] = field(default_factory=list)
    tables_count: int = 0
    pictures_count: int = 0
```

`skripsi2md/convert.py`:

```python
from pathlib import Path

from skripsi2md.model import Block, ConvertedDoc

_DocumentConverter = None


def _get_converter():
    """Lazy import: keeps module import docling-free (unit tests stay fast)."""
    global _DocumentConverter
    if _DocumentConverter is None:
        from docling.document_converter import DocumentConverter

        _DocumentConverter = DocumentConverter
    return _DocumentConverter


def convert_docx(path: Path) -> ConvertedDoc:
    """Map docling items to plain blocks via duck-typing (no docling types leak)."""
    result = _get_converter().convert(str(path))
    doc = result.document
    blocks: list[Block] = []
    for item, _depth in doc.iterate_items():
        if hasattr(item, "level") and hasattr(item, "text"):
            blocks.append(Block(kind="heading", level=item.level, text=item.text))
        elif hasattr(item, "image"):
            blocks.append(Block(kind="picture",
                                image_uri=item.image.uri if item.image else None,
                                image_mime=item.image.mimetype if item.image else None))
        elif hasattr(item, "export_to_markdown"):
            blocks.append(Block(kind="table", md=item.export_to_markdown()))
        else:
            blocks.append(Block(kind="body", text=item.text))
    return ConvertedDoc(blocks=blocks,
                        tables_count=len(doc.tables),
                        pictures_count=len(doc.pictures))
```

- [ ] **Step 4: Run unit test to verify it passes**

Run: `D:\Jeli\myenv\Scripts\python.exe -m pytest tests/test_docx2md_convert.py -q`
Expected: PASS.

- [ ] **Step 5: Write the integration test (real docling, marked)**

Append to `tests/test_docx2md_convert.py`:

```python
import pytest

from skripsi2md.convert import convert_docx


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
    assert "BAB I" in [b.text for b in conv.blocks if b.kind == "heading"][0]
```

- [ ] **Step 6: Run integration test**

Run: `D:\Jeli\myenv\Scripts\python.exe -m pytest -m integration tests/test_docx2md_convert.py -q`
Note: first docling import loads torch — allow ~60s. If `item.export_to_markdown()` does not exist on `TableItem`, use `str(item.export_to_dict())` fallback in `convert.py` and adjust. Expected: PASS.

- [ ] **Step 7: Commit**

```bash
git add skripsi2md/model.py skripsi2md/convert.py tests/test_docx2md_convert.py
git commit -m "feat: docling converter mapping docx items to plain blocks"
```

---

### Task 3: Heading classification with fallback (headings.py)

**Files:**
- Create: `skripsi2md/headings.py`, `tests/test_docx2md_headings.py`

**Interfaces:**
- Consumes: `Block`, `ConvertedDoc` (Task 2).
- Produces:
  - `classify_headings(converted: ConvertedDoc) -> tuple[list[Block], list[dict]]` — returns (reclassified blocks, warnings). Warning dict: `{"jenis": "promote"|"demote", "line": int, "teks": str}` (line = 1-based index in block list).
  - Decision rules (exact):
    - `_is_numbered(text)`: `^BAB\s+[IVXLCDM\d]+` (case-insensitive) OR `^\d+\.\d+(\.\d+)?\s`.
    - `_looks_like_heading(text)`: strip; False if empty; False if len > 100; True if `_is_numbered`; False if ends with one of `. , ; :`; False if matches `^\d+(\s|$)`; else True.
    - Styled heading (`kind == "heading"`): if `_looks_like_heading` → keep (level = docling level, capped 1..6). Else → demote to `kind="body"` + warning.
    - Body (`kind == "body"`): if `^BAB\s+[IVXLCDM\d]+` (case-insensitive) and len < 100 → promote to `level=1` + warning. Elif `^\d+\.\d+(\.\d+)?\s` and len < 100 → promote to `level = 2 + text.count(".")` + warning.
    - All other kinds (table/picture) pass through untouched.

- [ ] **Step 1: Write the failing tests**

`tests/test_docx2md_headings.py`:

```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `D:\Jeli\myenv\Scripts\python.exe -m pytest tests/test_docx2md_headings.py -q`
Expected: FAIL — `ModuleNotFoundError: skripsi2md.headings`.

- [ ] **Step 3: Write minimal implementation**

`skripsi2md/headings.py`:

```python
import re

from skripsi2md.model import Block, ConvertedDoc

_RE_BAB = re.compile(r"^BAB\s+[IVXLCDM\d]+", re.IGNORECASE)
_RE_NUM = re.compile(r"^\d+\.\d+(\.\d+)?\s")
_RE_YEAR = re.compile(r"^\d+(\s|$)")


def _is_numbered(text: str) -> bool:
    return bool(_RE_BAB.match(text) or _RE_NUM.match(text))


def _looks_like_heading(text: str) -> bool:
    t = text.strip()
    if not t:
        return False
    if len(t) > 100:
        return False
    if _is_numbered(t):
        return True
    if t.endswith((".", ",", ";", ":")):
        return False
    if _RE_YEAR.match(t):
        return False
    return True


def classify_headings(converted: ConvertedDoc) -> tuple[list[Block], list[dict]]:
    blocks = list(converted.blocks)
    warnings: list[dict] = []
    for i, b in enumerate(blocks):
        if b.kind == "heading" and b.text:
            if not _looks_like_heading(b.text):
                warnings.append({"jenis": "demote", "line": i + 1, "teks": b.text[:80]})
                b.kind = "body"
        elif b.kind == "body" and b.text:
            t = b.text.strip()
            if _RE_BAB.match(t) and len(t) < 100:
                warnings.append({"jenis": "promote", "line": i + 1, "teks": t[:80]})
                b.kind = "heading"
                b.level = 1
            elif _RE_NUM.match(t) and len(t) < 100:
                warnings.append({"jenis": "promote", "line": i + 1, "teks": t[:80]})
                b.kind = "heading"
                b.level = 2 + t.count(".")
    return blocks, warnings
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `D:\Jeli\myenv\Scripts\python.exe -m pytest tests/test_docx2md_headings.py -q`
Expected: 7 PASS.

- [ ] **Step 5: Commit**

```bash
git add skripsi2md/headings.py tests/test_docx2md_headings.py
git commit -m "feat: heading classification with promote/demote fallback"
```

---

### Task 4: Per-BAB chunking with front-matter (split.py)

**Files:**
- Create: `skripsi2md/split.py`, `tests/test_docx2md_split.py`

**Interfaces:**
- Consumes: `Block` list after `classify_headings` (Task 3).
- Produces:
  - `ROMAN: dict[str, int]` — `{"I":1,"II":2,"III":3,"IV":4,"V":5}`.
  - `split_babs(blocks: list[Block], sumber: str) -> list[BabChunk]` where
    `BabChunk(bab: int, judul: str, filename: str, blocks: list[Block], heading_levels: list[int], gambar: int, tabel: int)` (dataclass in `split.py`).
  - `slugify(text: str) -> str` — lowercase, non-alnum → `_`, strip `_`, collapse repeats, trim to 40 chars.
  - `filename_for(bab: int, judul: str) -> str` — `bab{bab}_{slug}.md`; pre-BAB → `bab0_pendahuluan_dokumen.md`.
  - `render_front_matter(chunk: BabChunk, sumber: str) -> str` — exact YAML keys per Global Constraints.

- [ ] **Step 1: Write the failing tests**

`tests/test_docx2md_split.py`:

```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `D:\Jeli\myenv\Scripts\python.exe -m pytest tests/test_docx2md_split.py -q`
Expected: FAIL — module missing.

- [ ] **Step 3: Write minimal implementation**

`skripsi2md/split.py`:

```python
import re
from dataclasses import dataclass, field

from skripsi2md.model import Block

ROMAN = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5}


@dataclass
class BabChunk:
    bab: int
    judul: str
    filename: str
    blocks: list[Block] = field(default_factory=list)
    heading_levels: list[int] = field(default_factory=list)
    gambar: int = 0
    tabel: int = 0


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", text.lower()).strip("_")
    slug = re.sub(r"_+", "_", slug)
    return slug[:40].strip("_")


def filename_for(bab: int, judul: str) -> str:
    if bab == 0:
        return "bab0_pendahuluan_dokumen.md"
    return f"bab{bab}_{slugify(judul)}.md"


def _bab_number(text: str) -> int:
    m = re.match(r"^BAB\s+([IVXLCDM\d]+)", text, re.IGNORECASE)
    if not m:
        return 0
    num = m.group(1)
    return ROMAN.get(num.upper(), int(num) if num.isdigit() else 0)


def split_babs(blocks: list[Block], sumber: str) -> list[BabChunk]:
    chunks: list[BabChunk] = []
    current = BabChunk(bab=0, judul="PENDAHULUAN DOKUMEN",
                       filename=filename_for(0, ""))
    for b in blocks:
        if b.kind == "heading" and b.level == 1 and b.text:
            if _bab_number(b.text) != 0:
                num = _bab_number(b.text)
                judul = re.sub(r"^BAB\s+[IVXLCDM\d]+\s*", "", b.text.strip(), flags=re.IGNORECASE)
                chunks.append(current)
                current = BabChunk(bab=num, judul=judul or f"BAB {num}",
                                   filename=filename_for(num, judul))
                current.blocks.append(b)  # keep the BAB heading as chunk's first block
                current.heading_levels.append(1)
                continue
        current.blocks.append(b)
        if b.kind == "heading" and b.level and b.level not in current.heading_levels:
            current.heading_levels.append(b.level)
        if b.kind == "picture":
            current.gambar += 1
        if b.kind == "table":
            current.tabel += 1
    chunks.append(current)
    return [c for c in chunks if c.blocks or c.bab == 0]


def render_front_matter(chunk: BabChunk, sumber: str) -> str:
    return (
        "---\n"
        f"bab: {chunk.bab}\n"
        f"judul: {chunk.judul}\n"
        f"order: {chunk.bab}\n"
        f"sumber: {sumber}\n"
        f"heading_levels: {sorted(set(chunk.heading_levels))}\n"
        f"gambar: {chunk.gambar}\n"
        f"tabel: {chunk.tabel}\n"
        "---\n"
    )
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `D:\Jeli\myenv\Scripts\python.exe -m pytest tests/test_docx2md_split.py -q`
Expected: 4 PASS.

- [ ] **Step 5: Commit**

```bash
git add skripsi2md/split.py tests/test_docx2md_split.py
git commit -m "feat: per-BAB chunking with front-matter metadata"
```

---

### Task 5: Image extraction and caption enrichment (images.py)

**Files:**
- Create: `skripsi2md/images.py`, `tests/test_docx2md_images.py`

**Interfaces:**
- Consumes: `Block` picture blocks (Task 2) with `image_uri` = base64 data URI, chunked per BAB (Task 4).
- Produces:
  - `decode_image(image_uri: str) -> bytes | None` — parses `data:<mime>;base64,<b64>`; None on malformed.
  - `ext_mime(mime: str) -> str` — `image/png` → `png`; `image/jpeg` → `jpg`; unknown → `bin`.
  - `write_images(blocks: list[Block], out_dir: Path, bab: int) -> tuple[list[str], list[dict]]` — writes `gambar-<bab>-<n>.<ext>`, returns (written relative paths, warnings).
  - `enrich_captions(chunk_markdown: str, caption_map: dict[str, str]) -> str` — replaces `![...](images/gambar-X-Y.ext)` alt text with caption found in `caption_map` (default `Gambar X.Y`).
  - `find_captions(blocks: list[Block]) -> dict[str, str]` — key = image filename, value = nearest `body` text matching `^Gambar \d+(\.\d+)*` within the 3 preceding/following blocks of the picture.

- [ ] **Step 1: Write the failing tests**

`tests/test_docx2md_images.py`:

```python
import base64
from pathlib import Path

from skripsi2md.images import (decode_image, enrich_captions, ext_mime,
                               find_captions, write_images)
from skripsi2md.model import Block


def test_decode_image():
    b64 = base64.b64encode(b"\x89PNG\r\n").decode()
    data = decode_image(f"data:image/png;base64,{b64}")
    assert data == b"\x89PNG\r\n"


def test_decode_malformed_returns_none():
    assert decode_image("data:image/png;base64,!!notbase64!!") is None


def test_ext_mime():
    assert ext_mime("image/png") == "png"
    assert ext_mime("image/jpeg") == "jpg"
    assert ext_mime("application/octet-stream") == "bin"


def test_write_images(tmp_path: Path):
    b64 = base64.b64encode(b"abc").decode()
    blocks = [Block("picture", image_uri=f"data:image/png;base64,{b64}")]
    written, warns = write_images(blocks, tmp_path, bab=2)
    assert written == ["images/gambar-2-1.png"]
    assert (tmp_path / "images" / "gambar-2-1.png").read_bytes() == b"abc"
    assert warns == []


def test_find_captions_nearest():
    blocks = [
        Block("body", text="Gambar arsitektur di bawah ini:"),
        Block("picture", image_uri="data:image/png;base64,eA=="),
        Block("body", text="Gambar 2.1 Arsitektur Sistem yang Diusulkan"),
    ]
    caps = find_captions(blocks)
    assert len(caps) == 1
    assert list(caps.values())[0] == "Gambar 2.1 Arsitektur Sistem yang Diusulkan"


def test_enrich_captions():
    md = "![image](images/gambar-2-1.png)"
    out = enrich_captions(md, {"gambar-2-1.png": "Gambar 2.1 Arsitektur Sistem"})
    assert out == "![Gambar 2.1 Arsitektur Sistem](images/gambar-2-1.png)"
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `D:\Jeli\myenv\Scripts\python.exe -m pytest tests/test_docx2md_images.py -q`
Expected: FAIL — module missing.

- [ ] **Step 3: Write minimal implementation**

`skripsi2md/images.py`:

```python
import base64
import re
from pathlib import Path

from skripsi2md.model import Block

_MIME_EXT = {"image/png": "png", "image/jpeg": "jpg", "image/gif": "gif",
             "image/webp": "webp"}
_RE_CAPTION = re.compile(r"^Gambar\s+\d+(\.\d+)*\s", re.IGNORECASE)


def decode_image(image_uri: str) -> bytes | None:
    m = re.match(r"^data:([^;]+);base64,(.+)$", image_uri, re.DOTALL)
    if not m:
        return None
    try:
        return base64.b64decode(m.group(2), validate=True)
    except Exception:
        return None


def ext_mime(mime: str) -> str:
    return _MIME_EXT.get(mime, "bin")


def write_images(blocks: list[Block], out_dir: Path, bab: int) -> tuple[list[str], list[dict]]:
    img_dir = out_dir / "images"
    img_dir.mkdir(parents=True, exist_ok=True)
    written: list[str] = []
    warns: list[dict] = []
    n = 0
    for i, b in enumerate(blocks):
        if b.kind != "picture":
            continue
        n += 1
        mime = b.image_mime or "application/octet-stream"
        data = decode_image(b.image_uri) if b.image_uri else None
        if data is None:
            warns.append({"jenis": "image_decode_failed", "line": i + 1,
                          "teks": "gambar tidak bisa didecode"})
            continue
        name = f"gambar-{bab}-{n}.{ext_mime(mime)}"
        (img_dir / name).write_bytes(data)
        b.md = f"images/{name}"
        written.append(f"images/{name}")
    return written, warns


def find_captions(blocks: list[Block]) -> dict[str, str]:
    captions: dict[str, str] = {}
    for i, b in enumerate(blocks):
        if b.kind != "picture" or not b.md:
            continue
        name = b.md.rsplit("/", 1)[-1]
        for j in range(max(0, i - 3), min(len(blocks), i + 4)):
            nb = blocks[j]
            if nb.kind == "body" and nb.text and _RE_CAPTION.match(nb.text.strip()):
                captions[name] = nb.text.strip()
                break
    return captions


def enrich_captions(chunk_markdown: str, caption_map: dict[str, str]) -> str:
    out = chunk_markdown
    for name, cap in caption_map.items():
        out = out.replace(f"![image](images/{name})", f"![{cap}](images/{name})")
    return out
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `D:\Jeli\myenv\Scripts\python.exe -m pytest tests/test_docx2md_images.py -q`
Expected: 6 PASS.

- [ ] **Step 5: Commit**

```bash
git add skripsi2md/images.py tests/test_docx2md_images.py
git commit -m "feat: image extraction from base64 URIs with caption enrichment"
```

---

### Task 6: DOCX cross-verification (verify.py)

**Files:**
- Create: `skripsi2md/verify.py`, `tests/test_docx2md_verify.py`

**Interfaces:**
- Consumes: source docx path (zipfile), `ConvertedDoc` counts (Task 2).
- Produces:
  - `count_docx_tables(docx_path: Path) -> int` — count `<w:tbl>` in `word/document.xml`.
  - `count_docx_media(docx_path: Path) -> int` — count entries under `word/media/`.
  - `verify_counts(docx_path: Path, converted: ConvertedDoc) -> list[dict]` — warnings with `{"jenis": "tabel_mismatch"|"gambar_mismatch", "docx": int, "docling": int}`.

- [ ] **Step 1: Write the failing tests**

`tests/test_docx2md_verify.py`:

```python
from pathlib import Path

from skripsi2md.model import ConvertedDoc
from skripsi2md.verify import count_docx_media, count_docx_tables, verify_counts


def test_counts_match_fixture(tmp_path: Path):
    from tests.fixtures import build_fixture_docx

    docx = build_fixture_docx(tmp_path / "v.docx")
    assert count_docx_tables(docx) == 1
    assert count_docx_media(docx) == 1


def test_verify_counts_ok(tmp_path: Path):
    from tests.fixtures import build_fixture_docx

    docx = build_fixture_docx(tmp_path / "v2.docx")
    conv = ConvertedDoc(tables_count=1, pictures_count=1)
    assert verify_counts(docx, conv) == []


def test_verify_counts_mismatch(tmp_path: Path):
    from tests.fixtures import build_fixture_docx

    docx = build_fixture_docx(tmp_path / "v3.docx")
    conv = ConvertedDoc(tables_count=0, pictures_count=0)
    warns = verify_counts(docx, conv)
    assert any(w["jenis"] == "tabel_mismatch" for w in warns)
    assert any(w["jenis"] == "gambar_mismatch" for w in warns)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `D:\Jeli\myenv\Scripts\python.exe -m pytest tests/test_docx2md_verify.py -q`
Expected: FAIL — module missing.

- [ ] **Step 3: Write minimal implementation**

`skripsi2md/verify.py`:

```python
import zipfile
from pathlib import Path

from skripsi2md.model import ConvertedDoc


def count_docx_tables(docx_path: Path) -> int:
    with zipfile.ZipFile(docx_path) as z:
        xml = z.read("word/document.xml").decode("utf-8")
    return xml.count("<w:tbl>")


def count_docx_media(docx_path: Path) -> int:
    with zipfile.ZipFile(docx_path) as z:
        return len([n for n in z.namelist() if n.startswith("word/media/")])


def verify_counts(docx_path: Path, converted: ConvertedDoc) -> list[dict]:
    warns: list[dict] = []
    t_docx = count_docx_tables(docx_path)
    if t_docx != converted.tables_count:
        warns.append({"jenis": "tabel_mismatch", "docx": t_docx,
                      "docling": converted.tables_count})
    m_docx = count_docx_media(docx_path)
    if m_docx != converted.pictures_count:
        warns.append({"jenis": "gambar_mismatch", "docx": m_docx,
                      "docling": converted.pictures_count})
    return warns
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `D:\Jeli\myenv\Scripts\python.exe -m pytest tests/test_docx2md_verify.py -q`
Expected: 3 PASS.

- [ ] **Step 5: Commit**

```bash
git add skripsi2md/verify.py tests/test_docx2md_verify.py
git commit -m "feat: DOCX zip cross-verification for tables and images"
```

---

### Task 7: Manifest + conversion report (manifest.py, report.py)

**Files:**
- Create: `skripsi2md/manifest.py`, `skripsi2md/report.py`, `tests/test_docx2md_manifest.py`

**Interfaces:**
- Consumes: `BabChunk` list (Task 4), warnings from `classify_headings` (Task 3) + `verify_counts` (Task 6), `ConvertedDoc`.
- Produces:
  - `write_manifest(out_dir: Path, sumber: str, chunks: list[BabChunk], warnings: list[dict]) -> Path` — writes `manifest.json` (schema per spec: `sumber`, `tanggal`, `bab` [{bab, file, judul, order, headings, gambar, tabel}], `warnings`).
  - `write_docling_json(out_dir: Path, converted: ConvertedDoc) -> Path` — writes `json/docling_full.json`. NOTE: `ConvertedDoc` does not carry the raw docling dict; therefore `convert_docx` must be extended in this task to also return `raw_dict` (see Step 3; `ConvertedDoc` gains field `raw_dict: dict | None = None` populated in `convert.py` from `doc.export_to_dict()`).
  - `count_formulas(markdown_files: list[Path]) -> int` — count `$$...$$` blocks in all files.
  - `render_report(sumber: str, chunks: list[BabChunk], warnings: list[dict], formula_count: int, verify_warns: list[dict]) -> str` — checklist lines `[OK]`/`[WARN]` per spec.
  - `write_report(out_dir: Path, content: str) -> Path`.

- [ ] **Step 1: Extend model + converter with raw dict (update tests first)**

Modify `tests/test_docx2md_convert.py` unit test to assert `result.raw_dict` is passed through:

```python
    assert result.raw_dict == {"pictures": [{"image": {"uri": "x"}}]}
```

and `_FakeDoc.export_to_dict`:

```python
class _FakeDoc:
    def iterate_items(self): ...
    def export_to_dict(self):
        return {"pictures": [{"image": {"uri": "x"}}]}
```

- [ ] **Step 2: Update implementation**

`model.py` — add field `raw_dict: dict | None = None` to `ConvertedDoc`.
`convert.py` — pass `raw_dict=doc.export_to_dict()` in the return.

- [ ] **Step 3: Write the failing manifest/report tests**

`tests/test_docx2md_manifest.py`:

```python
import json
from pathlib import Path

from skripsi2md.manifest import write_docling_json, write_manifest
from skripsi2md.report import count_formulas, render_report, write_report
from skripsi2md.split import BabChunk
from skripsi2md.model import Block, ConvertedDoc


def _chunks():
    h = [{"level": 2, "teks": "4.1 Hasil Implementasi"}]
    return [BabChunk(bab=4, judul="HASIL DAN PEMBAHASAN",
                     filename="bab4_hasil_dan_pembahasan.md",
                     blocks=[Block("table", md="|a|")],
                     heading_levels=[1, 2], gambar=1, tabel=1)]


def test_write_manifest(tmp_path: Path):
    path = write_manifest(tmp_path, "skripsi-jeli-final.docx", _chunks(),
                          [{"jenis": "promote", "line": 9, "teks": "BAB III METODOLOGI"}])
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["sumber"] == "skripsi-jeli-final.docx"
    assert data["bab"][0]["file"] == "bab4_hasil_dan_pembahasan.md"
    assert data["bab"][0]["headings"][0] == {"level": 2, "teks": "4.1 Hasil Implementasi"}
    assert data["warnings"][0]["jenis"] == "promote"


def test_write_docling_json(tmp_path: Path):
    conv = ConvertedDoc(raw_dict={"texts": []})
    path = write_docling_json(tmp_path, conv)
    assert json.loads(path.read_text(encoding="utf-8")) == {"texts": []}


def test_count_formulas(tmp_path: Path):
    f = tmp_path / "a.md"
    f.write_text("teks $$x = \\frac{a}{b}$$ dan $y$ lagi $$z$$", encoding="utf-8")
    assert count_formulas([f]) == 2


def test_render_report_ok_and_warn():
    warns = [{"jenis": "promote", "line": 9, "teks": "BAB III METODOLOGI"}]
    chunks = [BabChunk(bab=1, judul="P", filename="bab1.md", blocks=[],
                       heading_levels=[1], gambar=0, tabel=1)]
    report = render_report("skripsi-jeli-final.docx", chunks, warns, formula_count=2,
                           verify_warns=[])
    assert "[OK]  1/1 BAB terdeteksi" in report
    assert "[OK]  1 tabel" in report
    assert "[OK]  2 rumus LaTeX" in report
    assert "[WARN] 1 warning" in report


def test_write_report(tmp_path: Path):
    path = write_report(tmp_path, "# Laporan\n")
    assert path.name == "conversion_report.md"
    assert path.read_text(encoding="utf-8") == "# Laporan\n"
```

- [ ] **Step 4: Run tests to verify they fail**

Run: `D:\Jeli\myenv\Scripts\python.exe -m pytest tests/test_docx2md_manifest.py -q`
Expected: FAIL — module missing.

- [ ] **Step 5: Write minimal implementation**

`skripsi2md/manifest.py`:

```python
import json
from datetime import date
from pathlib import Path

from skripsi2md.model import ConvertedDoc
from skripsi2md.split import BabChunk


def write_manifest(out_dir: Path, sumber: str, chunks: list[BabChunk],
                   warnings: list[dict]) -> Path:
    data = {
        "sumber": sumber,
        "tanggal": date.today().isoformat(),
        "bab": [
            {
                "bab": c.bab,
                "file": c.filename,
                "judul": c.judul,
                "order": c.bab,
                "headings": [
                    {"level": b.level, "teks": b.text}
                    for b in c.blocks if b.kind == "heading" and b.text
                ],
                "gambar": c.gambar,
                "tabel": c.tabel,
            }
            for c in chunks
        ],
        "warnings": warnings,
    }
    path = out_dir / "manifest.json"
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def write_docling_json(out_dir: Path, converted: ConvertedDoc) -> Path:
    json_dir = out_dir / "json"
    json_dir.mkdir(parents=True, exist_ok=True)
    path = json_dir / "docling_full.json"
    path.write_text(json.dumps(converted.raw_dict or {}, ensure_ascii=False),
                    encoding="utf-8")
    return path
```

`skripsi2md/report.py`:

```python
import re
from pathlib import Path

from skripsi2md.split import BabChunk


def count_formulas(markdown_files: list[Path]) -> int:
    total = 0
    for f in markdown_files:
        text = f.read_text(encoding="utf-8")
        total += len(re.findall(r"\$\$[^$]+\$\$", text))
    return total


def render_report(sumber: str, chunks: list[BabChunk], warnings: list[dict],
                  formula_count: int, verify_warns: list[dict]) -> str:
    lines = [f"# Conversion Report — {sumber}", ""]
    n_bab = len([c for c in chunks if c.bab > 0])
    lines.append(f"[OK]  {n_bab}/{n_bab} BAB terdeteksi")
    t_total = sum(c.tabel for c in chunks)
    lines.append(f"[OK]  {t_total} tabel" if t_total else "[OK]  0 tabel")
    g_total = sum(c.gambar for c in chunks)
    lines.append(f"[OK]  {g_total} gambar diekstrak" if g_total else "[OK]  0 gambar")
    lines.append(f"[OK]  {formula_count} rumus LaTeX")
    for w in verify_warns:
        lines.append(f"[WARN] {w['jenis']}: docx={w.get('docx')} docling={w.get('docling')}")
    lines.append(f"[WARN] {len(warnings)} warning" if warnings else "[OK]  tanpa warning")
    for w in warnings:
        lines.append(f"  - {w['jenis']} @line {w['line']}: {w['teks']}")
    return "\n".join(lines) + "\n"


def write_report(out_dir: Path, content: str) -> Path:
    path = out_dir / "conversion_report.md"
    path.write_text(content, encoding="utf-8")
    return path
```

- [ ] **Step 6: Run tests to verify they pass**

Run: `D:\Jeli\myenv\Scripts\python.exe -m pytest tests/test_docx2md_manifest.py tests/test_docx2md_convert.py -q`
Expected: 6 + 1 PASS.

- [ ] **Step 7: Commit**

```bash
git add skripsi2md/manifest.py skripsi2md/report.py skripsi2md/model.py skripsi2md/convert.py tests/test_docx2md_manifest.py tests/test_docx2md_convert.py
git commit -m "feat: manifest.json, docling full JSON, and conversion report"
```

---

### Task 8: CLI wiring + end-to-end + idempotency

**Files:**
- Create: `skripsi2md/cli.py`, `skripsi2md/__main__.py`, `tests/test_docx2md_cli.py`

**Interfaces:**
- Consumes: everything above.
- Produces:
  - `run_pipeline(input_path: Path, out_dir: Path, force: bool) -> int` — orchestrates convert → classify → split → write per-BAB files (markdown rendered per chunk: heading `#`*level + text; table `md`; picture placeholder `![image](images/name)`; body text) → images → captions → manifest → docling json → report → returns exit code (0 ok, 1 fatal).
  - `main(argv: list[str] | None = None) -> int` — argparse; `--input` required; `--out` default `skripsi-md/`; `--force`.
  - Markdown render helper `render_chunk_markdown(chunk: BabChunk, caption_map: dict[str, str]) -> str` in `split.py` (append in this task):
    - heading → `'#' * level + ' ' + text`
    - body → text
    - table → md + blank line
    - picture → `![image](images/name)` then caption-enriched.
  - Exit code 1 only for fatal errors (docx missing, convert raises). Warnings do NOT change exit code.

- [ ] **Step 1: Write the failing tests**

`tests/test_docx2md_cli.py`:

```python
from pathlib import Path

from skripsi2md.cli import main, run_pipeline


def test_missing_input_exits_1(tmp_path):
    assert main(["--input", str(tmp_path / "nope.docx"), "--out", str(tmp_path / "o")]) == 1


def test_run_pipeline_ok(tmp_path):
    from tests.fixtures import build_fixture_docx

    docx = build_fixture_docx(tmp_path / "e2e.docx")
    out = tmp_path / "out"
    code = run_pipeline(docx, out, force=True)
    assert code == 0
    files = sorted(p.name for p in out.glob("bab*.md"))
    assert files == ["bab0_pendahuluan_dokumen.md", "bab1_pendahuluan.md",
                     "bab2_tinjauan_pustaka.md", "bab3_metodologi.md"]
    assert (out / "manifest.json").exists()
    assert (out / "json" / "docling_full.json").exists()
    assert (out / "conversion_report.md").exists()
    images = list((out / "images").glob("*.png"))
    assert len(images) == 1


def test_run_pipeline_idempotent(tmp_path):
    from tests.fixtures import build_fixture_docx

    docx = build_fixture_docx(tmp_path / "e2e2.docx")
    out = tmp_path / "out"
    assert run_pipeline(docx, out, force=True) == 0
    first = {p.name: p.read_bytes() for p in out.rglob("*") if p.is_file()}
    assert run_pipeline(docx, out, force=True) == 0
    second = {p.name: p.read_bytes() for p in out.rglob("*") if p.is_file()}
    assert first == second


def test_bab1_heading_levels_in_output(tmp_path):
    from tests.fixtures import build_fixture_docx

    docx = build_fixture_docx(tmp_path / "e2e3.docx")
    out = tmp_path / "out"
    run_pipeline(docx, out, force=True)
    text = (out / "bab1_pendahuluan.md").read_text(encoding="utf-8")
    assert "# BAB I PENDAHULUAN" in text
    assert "## 1.1 Latar Belakang" in text


def test_demoted_and_promoted_blocks(tmp_path):
    from tests.fixtures import build_fixture_docx

    docx = build_fixture_docx(tmp_path / "e2e4.docx")
    out = tmp_path / "out"
    run_pipeline(docx, out, force=True)
    bab2 = (out / "bab2_tinjauan_pustaka.md").read_text(encoding="utf-8")
    assert "# BAB III METODOLOGI" in bab2  # promoted body (before new bab3 chunk)
    assert "Ini paragraf panjang yang salah ter-style" in bab2  # demoted body stays in bab2
    bab3 = (out / "bab3_metodologi.md").read_text(encoding="utf-8")
    assert "## 3.1 Desain Penelitian" in bab3  # promoted body
    assert "Tahapan penelitian dijelaskan" in bab3
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `D:\Jeli\myenv\Scripts\python.exe -m pytest tests/test_docx2md_cli.py -q`
Expected: FAIL — module missing.

- [ ] **Step 3: Append render helper to split.py**

```python
def render_chunk_markdown(chunk: BabChunk, caption_map: dict[str, str]) -> str:
    lines: list[str] = []
    for b in chunk.blocks:
        if b.kind == "heading":
            lines.append(f"{'#' * min(b.level or 1, 6)} {b.text}")
        elif b.kind == "body":
            lines.append(b.text or "")
        elif b.kind == "table":
            lines.append(b.md or "")
        elif b.kind == "picture" and b.md:
            lines.append(f"![image]({b.md})")
        lines.append("")
    md = "\n".join(lines)
    return enrich_captions(md, caption_map)
```

(import `enrich_captions` from `skripsi2md.images`.)

- [ ] **Step 4: Write minimal implementation**

`skripsi2md/cli.py`:

```python
import argparse
import shutil
import sys
from pathlib import Path

from skripsi2md.convert import convert_docx
from skripsi2md.headings import classify_headings
from skripsi2md.images import find_captions, write_images
from skripsi2md.manifest import write_docling_json, write_manifest
from skripsi2md.report import count_formulas, render_report, write_report
from skripsi2md.split import render_chunk_markdown, render_front_matter, split_babs
from skripsi2md.verify import verify_counts


def run_pipeline(input_path: Path, out_dir: Path, force: bool) -> int:
    if not input_path.exists():
        print(f"FATAL: input tidak ditemukan: {input_path}", file=sys.stderr)
        return 1
    out_dir = Path(out_dir)
    if out_dir.exists():
        if not force:
            print(f"FATAL: {out_dir} sudah ada. Gunakan --force untuk menimpa.",
                  file=sys.stderr)
            return 1
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)
    sumber = input_path.name

    try:
        converted = convert_docx(input_path)
    except Exception as exc:  # noqa: BLE001
        print(f"FATAL: konversi docling gagal: {exc}", file=sys.stderr)
        return 1

    blocks, head_warns = classify_headings(converted)
    chunks = split_babs(blocks, sumber)
    all_warns = list(head_warns)

    for chunk in chunks:
        written, img_warns = write_images(chunk.blocks, out_dir, chunk.bab)
        all_warns.extend(img_warns)
        captions = find_captions(chunk.blocks)
        md = render_front_matter(chunk, sumber) + render_chunk_markdown(chunk, captions)
        (out_dir / chunk.filename).write_text(md, encoding="utf-8")

    verify_warns = verify_counts(input_path, converted)
    all_warns.extend(verify_warns)
    write_manifest(out_dir, sumber, chunks, all_warns)
    write_docling_json(out_dir, converted)

    md_files = [out_dir / c.filename for c in chunks]
    report = render_report(sumber, chunks, all_warns, count_formulas(md_files),
                           verify_warns)
    write_report(out_dir, report)
    print(f"OK: {len(chunks)} bab → {out_dir}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="skripsi2md",
                                     description="DOCX skripsi → Markdown per-BAB")
    parser.add_argument("--input", required=True, help="path ke file .docx")
    parser.add_argument("--out", default="skripsi-md/", help="dir output (default skripsi-md/)")
    parser.add_argument("--force", action="store_true",
                        help="timpa dir output jika sudah ada")
    args = parser.parse_args(argv)
    return run_pipeline(Path(args.input), Path(args.out), args.force)


if __name__ == "__main__":
    sys.exit(main())
```

`skripsi2md/__main__.py`:

```python
import sys

from skripsi2md.cli import main

sys.exit(main())
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `D:\Jeli\myenv\Scripts\python.exe -m pytest tests/test_docx2md_cli.py -q`
Expected: 5 PASS.

- [ ] **Step 6: Run FULL unit suite for this package**

Run: `D:\Jeli\myenv\Scripts\python.exe -m pytest tests/test_docx2md_fixture.py tests/test_docx2md_convert.py tests/test_docx2md_headings.py tests/test_docx2md_split.py tests/test_docx2md_images.py tests/test_docx2md_verify.py tests/test_docx2md_manifest.py tests/test_docx2md_cli.py -q`
Expected: all PASS (integration-marked tests are skipped by default).

- [ ] **Step 7: Commit**

```bash
git add skripsi2md/cli.py skripsi2md/__main__.py skripsi2md/split.py tests/test_docx2md_cli.py
git commit -m "feat: CLI wiring, end-to-end pipeline, and idempotency tests"
```

---

### Task 9: Real conversion + DoD verification + docs

**Files:**
- Create: nothing new.
- Modify: `AGENTS.md` (worktree) — add pipeline usage section.

- [ ] **Step 1: Run integration suite on fixture (real docling)**

Run: `D:\Jeli\myenv\Scripts\python.exe -m pytest -m integration tests/test_docx2md_convert.py tests/test_docx2md_cli.py -q`
Expected: all PASS (docling/torch import takes ~30-60s first time).

- [ ] **Step 2: Run real conversion**

Run:
```powershell
D:\Jeli\myenv\Scripts\python.exe -m skripsi2md --input "D:\Jeli\npu-rag-skripsi\skripsi-jeli-final.docx" --out skripsi-md --force
```
Expected: `OK: N bab → skripsi-md` and files `bab1_*.md`..`bab5_*.md` (+`bab0_*.md`).

- [ ] **Step 3: Verify DoD checklist**

- Read `skripsi-md/conversion_report.md` — confirm `[OK] 5/5 BAB terdeteksi`, table/gambar counts sane; investigate any `[WARN]` lines (e.g. `tabel_mismatch` → check whether docx uses exotic table markup; `gambar_mismatch` → check header/footer logos in `word/media/` that are not body pictures — acceptable if explained in report).
- Spot-check `skripsi-md/bab4_*.md`: open with Read tool — headings `#`/`##`/`###`, at least one valid table (pipe syntax), image refs `![Gambar 4.x ...](images/gambar-4-N.png)`, no `<!-- image -->` placeholders left.
- Grep all bab files: `rg "<!-- image -->" skripsi-md` → expect no matches.
- Grep headings sanity: `rg "^#" skripsi-md/bab*.md | head -30`.

- [ ] **Step 4: Check formulas survived**

Run: `rg "\$\$" skripsi-md` — confirm LaTeX blocks present where the skripsi has equations (BAB IV metric formulas); if 0 formulas found, note in report that DOCX used plain text math (not OMML).

- [ ] **Step 5: Confirm idempotency on real doc**

Run the Task 9 Step 2 command a second time; then `git status` — `skripsi-md/` must be ignored (no untracked entries).

- [ ] **Step 6: Update AGENTS.md**

Append a section mirroring the repo's existing doc style:

```markdown
## DOCX → Markdown Pipeline (skripsi2md)

```bash
cd .worktrees/fix-grade-sub-questions
python -m skripsi2md --input "D:\Jeli\npu-rag-skripsi\skripsi-jeli-final.docx" --out skripsi-md --force
```

- Output: `skripsi-md/` (per-BAB .md + front-matter, images/, manifest.json, json/docling_full.json, conversion_report.md)
- Unit: `pytest tests/test_docx2md_*.py -q`; integration: `pytest -m integration tests/test_docx2md_*.py -q`
- `skripsi2md/` TIDAK menyentuh `src/` (bukti eksperimen) — hanya baca skripsi.
```
```

- [ ] **Step 7: Commit**

```bash
git add AGENTS.md
git commit -m "docs: document skripsi2md pipeline in AGENTS.md"
```