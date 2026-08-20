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
