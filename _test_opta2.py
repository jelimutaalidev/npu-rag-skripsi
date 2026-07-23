import os, sys, json
sys.path.insert(0, os.getcwd())
from dotenv import load_dotenv
load_dotenv()

from src.ingest import load_chroma
from src.agentic_rag import build_agentic_rag
from src.conventional_rag import conventional_rag
from langchain_groq import ChatGroq
from langchain_core.rate_limiters import InMemoryRateLimiter

vs = load_chroma()
retriever = vs.as_retriever(search_kwargs={'k': 3})
rpm = InMemoryRateLimiter(requests_per_second=30/60, check_every_n_seconds=0.1, max_bucket_size=30)
llm = ChatGroq(model='openai/gpt-oss-120b', temperature=0, rate_limiter=rpm)

# Just test idx 2 with a direct retrieval to see FULL chunks
query = 'Apa saja tiga tipikal kelas perkuliahan yang ditawarkan untuk mahasiswa tingkat sarjana di Universitas Nusa Putra?'
print('FULL RAW CONTEXTS (direct retrieval):')
docs = retriever.invoke(query)
for i, d in enumerate(docs):
    print('--- CHUNK', i+1, '---')
    print('HEADERS:')
    for k in ['Header 1', 'Header 2', 'Header 3']:
        v = d.metadata.get(k)
        if v:
            print('  ' + k + ':', v)
    print('CONTENT:')
    print(d.page_content)
    print('LENGTH:', len(d.page_content))
    print()
