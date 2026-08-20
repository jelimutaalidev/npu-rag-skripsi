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
    result = _get_converter()().convert(str(path))
    doc = result.document
    blocks: list[Block] = []
    for item, _depth in doc.iterate_items():
        if hasattr(item, "level") and hasattr(item, "text"):
            blocks.append(Block(kind="heading", level=item.level, text=item.text))
        elif hasattr(item, "export_to_dataframe"):
            blocks.append(Block(kind="table", md=item.export_to_markdown(doc)))
        elif hasattr(item, "image"):
            blocks.append(Block(kind="picture",
                                image_uri=str(item.image.uri) if item.image else None,
                                image_mime=getattr(item.image, "mimetype", None) if item.image else None))
        else:
            blocks.append(Block(kind="body", text=item.text))
    return ConvertedDoc(blocks=blocks,
                        tables_count=len(getattr(doc, "tables", [])),
                        pictures_count=len(getattr(doc, "pictures", [])))
