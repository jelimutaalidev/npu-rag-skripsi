import os, sys, json
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.getcwd())
from dotenv import load_dotenv
load_dotenv()
from src.ingest import get_embeddings, COLLECTION_NAME
from langchain_chroma import Chroma

def query_chromadb(persist_dir, description, query_text, n_results=5):
    print('=' * 70)
    print(description, '(' + persist_dir + ')')
    print()
    embeddings = get_embeddings()
    vs = Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=embeddings,
        persist_directory=persist_dir,
    )
    
    # Search for "6 kegiatan ilmiah"
    results = vs.similarity_search_with_score(query_text, k=n_results)
    print('Search for: "' + query_text + '"')
    print('Results:', len(results))
    print()
    for i, (doc, score) in enumerate(results):
        print('--- Result', i+1, '---')
        print('Score:', score)
        print('Headers:', {k: doc.metadata.get(k) for k in ['Header 1', 'Header 2', 'Header 3']})
        print('Len:', len(doc.page_content))
        print('Content:')
        print(doc.page_content[:600] if 'kegiatan' in doc.page_content.lower() else doc.page_content[:300])
        print()
    
    # Also get collection count
    print('Total docs in collection:', vs._collection.count())
    print()
    return results

# Query OLD chroma_db
old_persist = os.path.join(os.pardir, 'data/chroma_db')
query_chromadb(old_persist, 'OLD CHROMADB (v2.1, main repo)', '6 kegiatan ilmiah syarat final project', n_results=5)

# Query NEW chroma_db (worktree)
new_persist = 'data/chroma_db'
query_chromadb(new_persist, 'NEW CHROMADB (Option A, worktree)', '6 kegiatan ilmiah syarat final project', n_results=5)
