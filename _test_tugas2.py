import os, sys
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
k_val = 3
retriever = vs.as_retriever(search_kwargs={'k': k_val})
rpm = InMemoryRateLimiter(requests_per_second=30/60, check_every_n_seconds=0.1, max_bucket_size=30)
llm = ChatGroq(model='openai/gpt-oss-120b', temperature=0, rate_limiter=rpm)
agent_fn = build_agentic_rag(retriever, llm)

qs = []
with open('data/eval/eval_questions.jsonl', 'r', encoding='utf-8') as f:
    for line in f:
        qs.append(__import__('json').loads(line.strip()))

for idx in [2, 5]:
    q = qs[idx]
    question = q['question']
    gt = q['ground_truth']

    print('=' * 70)
    print(f'IDX {idx}')
    print(f'Question: {question}')
    print()

    # ── CONVENTIONAL (baseline, single-shot) ──
    print('─── CONVENTIONAL BASELINE ───')
    conv = conventional_rag(question, retriever, llm)
    print(f'Answer: {conv["answer"]}')
    print(f'Contexts ({len(conv["contexts"])} chunks, k={k_val}):')
    for i, ctx in enumerate(conv["contexts"]):
        s = conv["sources"][i] if i < len(conv["sources"]) else {}
        preview = ctx[:200].replace('\n', ' ')
        print(f'  [{i+1}] len={len(ctx)} | H1={str(s.get("header_1",""))[:40]} | H2={str(s.get("header_2",""))[:40]}')
        print(f'       {preview}')
    print()
    print(f'BASELINE has kegiatan ilmiah?: {"kegiatan ilmiah" in conv["answer"].lower() or "6 kegiatan" in conv["answer"].lower()}')
    print(f'BASELINE has reguler+blended+internasional?: {all(t in conv["answer"].lower() for t in ["reguler", "blended", "internasional"])}')
    print()

    # ── AGENTIC (self-correcting with iterative retrieval) ──
    print('─── AGENTIC RAG ───')
    agent = agent_fn(question)
    print(f'Iterations: {agent["iterations"]}')
    print(f'Previous queries ({len(agent["previous_queries"])}):')
    for pq in agent["previous_queries"]:
        print(f'  - {pq}')
    print(f'Main intent: {agent["main_intent"]}')
    print(f'Sub-questions ({len(agent["sub_questions"])}):')
    for sq in agent["sub_questions"]:
        print(f'  - {sq}')
    print(f'Sub answers ({len(agent["sub_answers"])}):')
    for sa in agent["sub_answers"]:
        print(f'  - {sa["sub_q"][:80]}: {"FOUND" if sa.get("found") else "NOT FOUND"}')
    print(f'Contexts retrieved ({len(agent["contexts"])} retrievals × k={k_val}):')
    for i, ctx in enumerate(agent["contexts"]):
        preview = ctx[:200].replace('\n', ' ')
        print(f'  [{i+1}] len={len(ctx)}')
        print(f'       {preview}')
    print(f'Answer: {agent["answer"]}')
    print()
    print(f'AGENTIC has kegiatan ilmiah?: {"kegiatan ilmiah" in agent["answer"].lower() or "6 kegiatan" in agent["answer"].lower()}')
    print(f'AGENTIC has reguler+blended+internasional?: {all(t in agent["answer"].lower() for t in ["reguler", "blended", "internasional"])}')
    print()

    # ── GAP ANALYSIS ──
    print('─── GAP ANALYSIS ───')
    ans_b = conv["answer"].lower()
    ans_a = agent["answer"].lower()
    if idx == 2:
        has_b = all(t in ans_b for t in ["reguler", "blended", "internasional"])
        has_a = all(t in ans_a for t in ["reguler", "blended", "internasional"])
    else:
        has_b = ("kegiatan ilmiah" in ans_b or "6 kegiatan" in ans_b) and ("sertifikat" in ans_b or "8 sertifikat" in ans_b)
        has_a = ("kegiatan ilmiah" in ans_a or "6 kegiatan" in ans_a) and ("sertifikat" in ans_a or "8 sertifikat" in ans_a)
    print(f'Baseline answer complete: {has_b}')
    print(f'Agentic answer complete:  {has_a}')
    print(f'Agentic iterations:       {agent["iterations"]}')
    print(f'Gap: baseline{" " if has_b else " NOT"} complete, agentic{" " if has_a else " NOT"} complete via {agent["iterations"]} iterations')
    print(f'Thesis implication: {"⚠️ gap minimal (baseline also succeeds) - weakens differentiation" if has_b and has_a else "✅ gap exists (baseline FAILS, agentic needs iterations) - supports thesis claim"}')
    print()
    print(f'Ground truth: {gt}')
    print()
