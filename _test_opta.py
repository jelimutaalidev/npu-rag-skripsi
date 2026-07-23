import os, sys, json
sys.path.insert(0, os.getcwd())
from dotenv import load_dotenv
load_dotenv()

from src.ingest import load_chroma
from src.agentic_rag import build_agentic_rag
from src.conventional_rag import conventional_rag
from langchain_groq import ChatGroq
from langchain_core.rate_limiters import InMemoryRateLimiter

# Setup
vs = load_chroma()
retriever = vs.as_retriever(search_kwargs={'k': 3})
rpm = InMemoryRateLimiter(requests_per_second=30/60, check_every_n_seconds=0.1, max_bucket_size=30)
llm = ChatGroq(model='openai/gpt-oss-120b', temperature=0, rate_limiter=rpm)
agent_fn = build_agentic_rag(retriever, llm)

# Load questions
qs = []
with open('data/eval/eval_questions.jsonl', 'r', encoding='utf-8') as f:
    for i, line in enumerate(f):
        q = json.loads(line.strip())
        qs.append(q)

# Load old results for comparison
def load_old_results(filepath):
    old = {}
    if os.path.exists(filepath):
        with open(filepath, 'r', encoding='utf-8') as f:
            for line in f:
                r = json.loads(line.strip())
                old[r.get('question', '')] = r
    return old

old_agentic = load_old_results(os.path.join(os.pardir, 'data/results/agentic-v2.1-bakup/results.jsonl'))
old_conventional = load_old_results(os.path.join(os.pardir, 'data/results/conventional/results_conventional.jsonl'))

targets = [2, 5]
results = []

for idx in targets:
    q = qs[idx]
    question = q['question']
    gt = q['ground_truth']
    
    print('=' * 70)
    print('IDX', idx, ':', question[:80])
    print('GT:', gt[:80])
    print()
    
    # --- Agentic RAG ---
    print('--- AGENTIC RAG ---')
    agentic_result = agent_fn(question)
    agentic_answer = agentic_result.get('answer', '')
    agentic_contexts = agentic_result.get('contexts', [])
    agentic_queries = agentic_result.get('previous_queries', [])
    print('Queries:', ' | '.join(agentic_queries))
    print()
    print('CONTEXT (' + str(len(agentic_contexts)) + ' chunks):')
    for ci, c in enumerate(agentic_contexts):
        print('  [' + str(ci+1) + '] ' + c[:300] + '...')
    print()
    print('ANSWER:')
    print(agentic_answer[:600])
    print()
    
    # --- Conventional RAG ---
    print('--- CONVENTIONAL RAG ---')
    conv_result = conventional_rag(question, retriever, llm)
    conv_answer = conv_result.get('answer', '')
    conv_contexts = conv_result.get('contexts', [])
    print('CONTEXT (' + str(len(conv_contexts)) + ' chunks):')
    for ci, c in enumerate(conv_contexts):
        print('  [' + str(ci+1) + '] ' + c[:300] + '...')
    print()
    print('ANSWER:')
    print(conv_answer[:600])
    print()
    
    # Old comparison
    old_agt = old_agentic.get(question, {})
    old_conv = old_conventional.get(question, {})
    
    entry = {
        'idx': idx,
        'question': question,
        'ground_truth': gt,
        'option_a': {
            'agentic': {
                'answer': agentic_answer,
                'contexts': agentic_contexts,
                'queries': agentic_queries,
                'iterations': agentic_result.get('iterations'),
                'sub_answers': agentic_result.get('sub_answers'),
                'sub_questions': agentic_result.get('sub_questions'),
            },
            'conventional': {
                'answer': conv_answer,
                'contexts': conv_contexts,
            }
        },
        'old_v2_1': {
            'agentic_answer': old_agt.get('answer', 'N/A'),
            'agentic_contexts': old_agt.get('contexts', []),
            'conventional_answer': old_conv.get('answer', 'N/A'),
            'conventional_contexts': old_conv.get('contexts', []),
        }
    }
    results.append(entry)

# Save
out_path = 'data/results/test_opta_idx2_idx5.json'
os.makedirs(os.path.dirname(out_path), exist_ok=True)
with open(out_path, 'w', encoding='utf-8') as f:
    json.dump(results, f, ensure_ascii=False, indent=2)
print('Saved to', out_path)
print()
print('DONE.')
