import os, sys, json
sys.path.insert(0, os.getcwd())
from dotenv import load_dotenv
load_dotenv()
from src.ingest import load_chroma
from src.agentic_rag import build_agentic_rag
from src.conventional_rag import conventional_rag
from langchain_groq import ChatGroq
from langchain_core.rate_limiters import InMemoryRateLimiter
import difflib

vs = load_chroma()
retriever = vs.as_retriever(search_kwargs={'k': 3})
rpm = InMemoryRateLimiter(requests_per_second=30/60, check_every_n_seconds=0.1, max_bucket_size=30)
llm = ChatGroq(model='openai/gpt-oss-120b', temperature=0, rate_limiter=rpm)
agent_fn = build_agentic_rag(retriever, llm)

qs = []
with open('data/eval/eval_questions.jsonl', 'r', encoding='utf-8') as f:
    for i, line in enumerate(f):
        q = json.loads(line.strip())
        qs.append(q)

for idx in [2, 5]:
    q = qs[idx]
    question = q['question']
    gt = q['ground_truth']
    print('=' * 70)
    print('IDX', idx, ':', question[:80])
    print()

    # Agentic
    agent_result = agent_fn(question)
    print('Agentic answer:')
    print(agent_result['answer'][:400])
    print()

    # Conventional  
    conv = conventional_rag(question, retriever, llm)
    print('Conventional answer:')
    print(conv['answer'][:400])
    print()

    # FULL raw contexts from direct retrieval
    docs = retriever.invoke(question)
    print('Retrieved chunks (' + str(len(docs)) + '):')
    for i, d in enumerate(docs):
        print('  [' + str(i+1) + '] len=' + str(len(d.page_content)) + ' | headers: ', end='')
        for k in ['Header 1', 'Header 2', 'Header 3']:
            v = d.metadata.get(k, '')
            if v: print(k + '=' + v + ' ', end='')
        print()
        print('    Content: ' + d.page_content[:200])
    print()
