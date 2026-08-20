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
            _no_punct = not t.endswith((".", ",", ";", ":"))
            if _RE_BAB.match(t) and len(t) < 100 and _no_punct:
                warnings.append({"jenis": "promote", "line": i + 1, "teks": t[:80]})
                b.kind = "heading"
                b.level = 1
            elif _RE_NUM.match(t) and len(t) < 100 and _no_punct:
                warnings.append({"jenis": "promote", "line": i + 1, "teks": t[:80]})
                b.kind = "heading"
                b.level = 1 + t.count(".")
    return blocks, warnings