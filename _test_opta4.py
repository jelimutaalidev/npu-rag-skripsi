import os, sys, json
sys.stdout.reconfigure(encoding='utf-8')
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
agent_fn = build_agentic_rag(retriever, llm)

qs = []
with open('data/eval/eval_questions.jsonl', 'r', encoding='utf-8') as f:
    for i, line in enumerate(f):
        q = json.loads(line.strip())
        qs.append(q)

out = []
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
        h1 = d.metadata.get('Header 1', '')
        h2 = d.metadata.get('Header 2', '')
        h3 = d.metadata.get('Header 3', '')
        print('  [' + str(i+1) + '] len=' + str(len(d.page_content)) + ' | ' + h1 + ' / ' + h2 + ' / ' + h3)
        print('    Content: ' + d.page_content[:250])
    print()

    out.append({
        'idx': idx,
        'question': question,
        'ground_truth': gt,
        'agentic_answer': agent_result['answer'],
        'conventional_answer': conv['answer'],
        'retrieved_chunks': [{'len': len(d.page_content), 'header_1': d.metadata.get('Header 1',''), 'header_2': d.metadata.get('Header 2',''), 'header_3': d.metadata.get('Header 3',''), 'content': d.page_content} for d in docs],
    })

with open('data/results/test_opta_idx2_idx5.json', 'w', encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False, indent=2)
print('Saved to data/results/test_opta_idx2_idx5.json')
