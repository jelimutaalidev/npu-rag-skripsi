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
    return [c for c in chunks if c.blocks]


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