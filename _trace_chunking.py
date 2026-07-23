"""
Trace EXACTLY how section 2.7.2 is split by MarkdownHeaderTextSplitter + RecursiveCharacterTextSplitter.
"""
import os, sys
sys.stdout.reconfigure(encoding='utf-8')
os.environ['LANGSMITH_TRACING'] = 'false'
os.environ['LANGCHAIN_TRACING_V2'] = 'false'

sys.path.insert(0, r'E:\Dev\langchain-project\npu-rag-skripsi\.worktrees\fix-grade-sub-questions')
os.chdir(r'E:\Dev\langchain-project\npu-rag-skripsi\.worktrees\fix-grade-sub-questions')
from dotenv import load_dotenv
load_dotenv()
from langchain_text_splitters import MarkdownHeaderTextSplitter, RecursiveCharacterTextSplitter

with open(r'E:\Dev\langchain-project\npu-rag-skripsi\.worktrees\fix-grade-sub-questions\data\raw\parsed_output.md', 'r', encoding='utf-8') as f:
    md = f.read()

# Re-create the EXACT splitter from ingest.py
headers_to_split_on = [("#", "Header 1"), ("##", "Header 2")]
header_splitter = MarkdownHeaderTextSplitter(headers_to_split_on=headers_to_split_on)
header_docs = header_splitter.split_text(md)

print(f'=== MarkdownHeaderTextSplitter created {len(header_docs)} docs ===')

# Cari semua header_docs untuk section 2.7.2
for i, doc in enumerate(header_docs):
    h1 = doc.metadata.get('Header 1', '')
    h2 = doc.metadata.get('Header 2', '')
    if '2.7.2' in h2 or '2.7.2' in doc.page_content[:100]:
        print(f'\nHeader doc [{i}]:')
        print(f'  h1="{h1}" h2="{h2}"')
        print(f'  length={len(doc.page_content)}c')
        print(f'  content:')
        print(doc.page_content)
        print(f'  ---END header_doc [{i}]---')
        
        # Cek apakah header doc mengandung 30 sks
        print(f'  "30 sks" in content: {"30 sks" in doc.page_content.lower()}')

print('\n\n=== SIMULATE RecursiveCharacterTextSplitter ===')
char_splitter = RecursiveCharacterTextSplitter(chunk_size=2000, chunk_overlap=200)
# Ambil header_doc yang mengandung 2.7.2 dan trace splitting
target_docs = [d for d in header_docs if '2.7.2' in (d.metadata.get('Header 2','') or '')]
for doc in target_docs:
    chunks = char_splitter.split_documents([doc])
    print(f'\nHeader doc (h2="{doc.metadata.get("Header 2","")}") → {len(chunks)} chunks:')
    for j, chunk in enumerate(chunks):
        print(f'  Chunk [{j}]: {len(chunk.page_content)}c')
        print(f'    "30 sks" in chunk: {"30 sks" in chunk.page_content.lower()}')
        print(f'    First 200: {chunk.page_content[:200]}')
        print(f'    Last 200: {chunk.page_content[-200:]}')
