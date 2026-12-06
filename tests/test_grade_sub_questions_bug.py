"""Phase 3: Confirm bug in grade_sub_questions — run idx 6 & 7 with CURRENT code + DIRECT INVOKE.
Bypasses the run() wrapper to check intermediate state from graph.invoke()."""
import os
import sys
import json

_project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

sys.stdout.reconfigure(encoding='utf-8') if hasattr(sys.stdout, 'reconfigure') else None

from dotenv import load_dotenv
load_dotenv()

from src.agentic_rag import (
    build_agentic_rag,
    AgentState,
    DECOMPOSE_PROMPT,
    GRADE_SUB_PROMPT,
    REWRITE_PROMPT,
    SYNTHESIZE_PROMPT,
    MAX_ITERATIONS,
    Decomposition,
)
from src.ingest import load_chroma
from langchain_groq import ChatGroq
from langchain_core.rate_limiters import InMemoryRateLimiter
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import StateGraph, MessagesState, START, END
from langgraph.prebuilt import ToolNode
from langchain.tools import tool
from typing import Literal

EVAL_FILE = "data/eval/eval_questions.jsonl"
RESULTS_FILE = "data/results/results_agentic_v2_test_idx6_7.jsonl"


def safe_print(text):
    try:
        print(text)
    except UnicodeEncodeError:
        print(text.encode('ascii', 'replace').decode('ascii'))


def print_sep(title):
    print(f"\n{'='*70}")
    print(f"  {title}")
    print(f"{'='*70}")


def load_eval_questions(filepath):
    questions = []
    with open(filepath, 'r', encoding='utf-8') as f:
        for i, line in enumerate(f):
            q = json.loads(line.strip())
            questions.append(q)
    return questions


def main():
    all_qs = load_eval_questions(EVAL_FILE)
    target_indices = [6, 7]
    targets = [(i, all_qs[i]) for i in target_indices]

    print_sep("PHASE 3: DIRECT GRAPH INVOKE DEBUG")
    for i, q in targets:
        print(f"  [{i}] {q['question'][:80]}...")

    print("\n  Loading retriever and LLM...")
    vs = load_chroma()
    retriever = vs.as_retriever(search_kwargs={"k": 3})

    rpm_limiter = InMemoryRateLimiter(
        requests_per_second=30 / 60,
        check_every_n_seconds=0.1,
        max_bucket_size=30,
    )
    llm = ChatGroq(model="openai/gpt-oss-120b", temperature=0, rate_limiter=rpm_limiter)

    # ------- Manually build the graph to instrument grade_sub_questions -------
    _last_retrieval_metadata: list[dict] = []

    @tool
    def search_handbook(query: str) -> str:
        docs = retriever.invoke(query)
        _last_retrieval_metadata.clear()
        for doc in docs:
            _last_retrieval_metadata.append({
                "header_1": doc.metadata.get("Header 1"),
                "header_2": doc.metadata.get("Header 2"),
                "header_3": doc.metadata.get("Header 3"),
            })
        return "\n\n".join(doc.page_content for doc in docs)

    tool_node = ToolNode([search_handbook])

    def decompose_question(state: AgentState):
        prompt = DECOMPOSE_PROMPT.format(question=state["messages"][0].content)
        llm_structured = llm.with_structured_output(Decomposition)
        result = llm_structured.invoke([{"role": "user", "content": prompt}])
        return {
            "main_intent": result.main_intent,
            "sub_questions": result.sub_questions,
        }

    def generate_query(state: AgentState):
        messages = [SystemMessage(content=SYSTEM_PROMPT)] + list(state["messages"])
        response = llm.bind_tools([search_handbook]).invoke(messages)
        return {"messages": [response]}

    def collect_contexts(state: AgentState):
        tool_result = state["messages"][-1]
        contexts = list(state.get("contexts", []))
        sources = list(state.get("sources", []))
        if hasattr(tool_result, "content") and tool_result.content:
            contexts.append(tool_result.content)
            sources.extend(_last_retrieval_metadata)

        previous_queries = list(state.get("previous_queries", []))
        for msg in reversed(state["messages"]):
            if hasattr(msg, "tool_calls") and msg.tool_calls:
                for tc in msg.tool_calls:
                    if tc.get("name") == "search_handbook":
                        query = tc.get("args", {}).get("query", "")
                        if query and query not in previous_queries:
                            previous_queries.append(query)
                break

        return {"contexts": contexts, "sources": sources, "previous_queries": previous_queries}

    # INSTRUMENTED version: prints what it does
    def grade_sub_questions_debug(state: AgentState) -> Literal["synthesize_answer", "rewrite_query"]:
        sub_qs = state.get("sub_questions", [])
        all_context = "\n\n".join(state.get("contexts", []))
        safe_print(f"\n  [DEBUG grade_sub_questions] sub_qs={sub_qs}")
        safe_print(f"  [DEBUG grade_sub_questions] contexts count={len(state.get('contexts', []))}")

        if not sub_qs:
            prompt = GRADE_SUB_PROMPT.format(
                sub_question=state["messages"][0].content,
                context=all_context,
            )
            response = llm.invoke([{"role": "user", "content": prompt}])
            is_yes = "ya" in response.content.strip().lower()
            safe_print(f"  [DEBUG grade_sub_questions] single question -> is_yes={is_yes}")
            return "synthesize_answer" if is_yes else "rewrite_query"

        results = []
        found_any = False
        for sq in sub_qs:
            prompt = GRADE_SUB_PROMPT.format(sub_question=sq, context=all_context)
            response = llm.invoke([{"role": "user", "content": prompt}])
            found = "ya" in response.content.strip().lower()
            results.append({"sub_q": sq, "found": found})
            safe_print(f"  [DEBUG grade_sub_questions]   sub_q='{sq[:40]}...' found={found}")
            if found:
                found_any = True

        state["sub_answers"] = results
        safe_print(f"  [DEBUG grade_sub_questions] SET state.sub_answers = {results}")
        safe_print(f"  [DEBUG grade_sub_questions] found_any={found_any} -> route={'synthesize_answer' if found_any else 'rewrite_query'}")
        if found_any:
            return "synthesize_answer"
        return "rewrite_query"

    def rewrite_query(state: AgentState):
        question = state["messages"][0].content
        previous_queries = state.get("previous_queries", [])
        previous_list = "\n".join(f"- {q}" for q in previous_queries) if previous_queries else "(none yet)"

        prompt = REWRITE_PROMPT.format(
            question=question,
            previous_queries=previous_list,
        )
        response = llm.invoke([{"role": "user", "content": prompt}])

        iteration = state.get("iteration", 0) + 1
        safe_print(f"  [DEBUG rewrite_query] iteration={iteration} rewrite='{response.content[:60]}...'")
        return {
            "messages": [HumanMessage(content=response.content)],
            "iteration": iteration,
        }

    def synthesize_answer(state: AgentState):
        question = state["messages"][0].content
        context = "\n\n".join(state.get("contexts", []))
        prompt = SYNTHESIZE_PROMPT.format(question=question, context=context)
        response = llm.invoke([{"role": "user", "content": prompt}])
        return {"messages": [response]}

    def route_on_tool_calls(state: AgentState) -> Literal["retrieve", END]:
        last_message = state["messages"][-1]
        if getattr(last_message, "tool_calls", None):
            return "retrieve"
        return END

    def route_on_iteration(state: AgentState) -> Literal["generate_query", "synthesize_answer"]:
        if state.get("iteration", 0) < MAX_ITERATIONS:
            return "generate_query"
        return "synthesize_answer"

    workflow = StateGraph(AgentState)

    workflow.add_node("decompose_question", decompose_question)
    workflow.add_node("generate_query", generate_query)
    workflow.add_node("retrieve", tool_node)
    workflow.add_node("collect_contexts", collect_contexts)
    workflow.add_node("rewrite_query", rewrite_query)
    workflow.add_node("synthesize_answer", synthesize_answer)

    workflow.add_edge(START, "decompose_question")
    workflow.add_edge("decompose_question", "generate_query")

    workflow.add_conditional_edges(
        "generate_query",
        route_on_tool_calls,
        {"retrieve": "retrieve", END: END},
    )

    workflow.add_edge("retrieve", "collect_contexts")

    workflow.add_conditional_edges(
        "collect_contexts",
        grade_sub_questions_debug,
        {"synthesize_answer": "synthesize_answer", "rewrite_query": "rewrite_query"},
    )

    workflow.add_conditional_edges(
        "rewrite_query",
        route_on_iteration,
        {"generate_query": "generate_query", "synthesize_answer": "synthesize_answer"},
    )

    workflow.add_edge("synthesize_answer", END)

    graph = workflow.compile()

    # ------- RUN TARGET QUESTIONS WITH FULL STATE LOGGING -------
    results = []
    for idx, q_data in targets:
        question = q_data["question"]
        ground_truth = q_data["ground_truth"]

        print_sep(f"RUNNING IDX {idx}")
        print(f"  Question: {question[:80]}...")
        print(f"  Ground truth: {ground_truth[:100]}...")

        initial_state = {
            "messages": [HumanMessage(content=question)],
            "iteration": 0,
            "contexts": [],
            "sources": [],
            "previous_queries": [],
            "main_intent": "",
            "sub_questions": [],
            "sub_answers": [],
            "_grade": "",
        }

        final_state = graph.invoke(initial_state)

        print(f"\n  === FINAL STATE KEYS ===")
        for key in [
            "iteration", "sub_questions", "sub_answers", 
            "main_intent", "contexts", "previous_queries",
        ]:
            val = final_state.get(key)
            if isinstance(val, list) and len(val) > 3:
                print(f"    {key}: {type(val).__name__} len={len(val)} first={str(val[0])[:50]}")
            else:
                print(f"    {key}: {val}")

        if final_state.get("sub_answers"):
            sa = final_state["sub_answers"]
            found = sum(1 for s in sa if s.get("found"))
            total = len(sa)
            print(f"\n  >>> Sub-answers: {found}/{total} found")
        elif final_state.get("sub_questions"):
            print(f"\n  >>> BUG CONFIRMED: sub_questions={final_state['sub_questions']} BUT sub_answers=[] (empty)")
            print(f"      grade_sub_questions conditional edge mutation did NOT persist to final state!")
        else:
            print(f"\n  >>> Single question (no sub-questions)")

        answer = final_state["messages"][-1].content if final_state.get("messages") else ""
        print(f"  Answer preview: {answer[:400]}...")

        results.append({
            "idx": idx,
            "question": question,
            "ground_truth": ground_truth,
            "answer": answer,
            "iterations": final_state.get("iteration", 0),
            "num_steps": len(final_state.get("messages", [])),
            "sub_questions": final_state.get("sub_questions", []),
            "sub_answers": final_state.get("sub_answers", []),
            "previous_queries": final_state.get("previous_queries", []),
        })

    os.makedirs(os.path.dirname(RESULTS_FILE), exist_ok=True)
    with open(RESULTS_FILE, 'w', encoding='utf-8') as f:
        for r in results:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    print(f"\n  Results saved to: {RESULTS_FILE}")

    print_sep("PHASE 3 SUMMARY")
    for r in results:
        sa = r["sub_answers"]
        sq = r["sub_questions"]
        if sq:
            found = sum(1 for s in sa if s.get("found"))
            total = len(sa)
            bug = "BUG: sub_answers empty" if not sa else (f"BUG: {found}/{total} answered but iter={r['iterations']}" if found < total and r['iterations'] < 2 else "OK")
            print(f"  [{r['idx']}] iter={r['iterations']} | sub_q={len(sq)} | sub_a={sa if sa else '(empty)'} | {bug}")
        else:
            print(f"  [{r['idx']}] iter={r['iterations']} | no sub-questions")


if __name__ == "__main__":
    main()
