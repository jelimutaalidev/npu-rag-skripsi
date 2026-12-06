import os, shutil, sys
sys.path.insert(0, os.getcwd())

chroma_dir = 'data/chroma_db'
if os.path.exists(chroma_dir):
    print('Deleting old chroma_db...')
    shutil.rmtree(chroma_dir)
    print('  Deleted.')

print('Parsing PDF to markdown via LlamaParse...')
from src.parse import parse_pdf_to_markdown
pdf_path = 'data/raw/Buku-Pedoman-Akademik-dan-Kemahasiswaan-2025_compressed.pdf'
markdown_text = parse_pdf_to_markdown(pdf_path)
print('  Parsed', len(markdown_text), 'chars of markdown.')

print('Ingesting with Option A chunking (no Header 3)...')
from src.ingest import ingest_markdown, CHUNKING_CONFIG
print('  Config:', CHUNKING_CONFIG)
vs = ingest_markdown(markdown_text)
print()
print('DONE.')
