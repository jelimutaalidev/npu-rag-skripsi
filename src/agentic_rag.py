"""Agentic RAG pipeline: Self-Correcting Agent with Iterative Retrieval using LangGraph StateGraph.

This implements the thesis requirement of "Self-Correcting Agent dengan Iterative Retrieval" with:
1. Iterative search (multiple retrieval rounds with strategic query reformulation)
2. Relevance evaluation — per sub-question grading (v2: sub-question decomposition + partial answer)
3. Query reformulation (analyze what's missing, generate targeted search queries)
4. Self-correction (refine approach based on retrieval feedback, avoid repeating queries)

Graph structure (v2):
    START -> decompose_question -> generate_query -> retrieve -> collect_contexts -> grade_sub_questions
                                                                                    ├─ synthesize_answer -> END
                                                                                    └─ rewrite_query -> generate_query (loop, max 5)
"""
from typing import Callable, Generator, Literal
from pydantic import BaseModel, Field
from langchain.tools import tool
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import StateGraph, MessagesState, START, END
from langgraph.prebuilt import ToolNode


SYSTEM_PROMPT = """Anda adalah asisten yang membantu menjawab pertanyaan tentang Buku Pedoman Akademik
dan Kemahasiswaan Universitas Nusa Putra.

ATURAN PENTING:
1. Anda WAJIB mencari informasi terlebih dahulu menggunakan search_handbook tool SEBELUM menjawab.
2. Jangan menjawab dari pengetahuan Anda sendiri. HANYA gunakan informasi dari hasil pencarian.
3. Jawab dalam Bahasa Indonesia.
4. Jika informasi tidak ditemukan setelah 3 kali pencarian, katakan: 'Saya tidak menemukan informasi tersebut dalam dokumen.'"""

DECOMPOSE_PROMPT = """Analisis pertanyaan berikut. Jika mengandung MULTIPLE sub-pertanyaan
yang membutuhkan informasi dari berbagai bagian dokumen, pisahkan menjadi sub-pertanyaan individual.
Jika hanya 1 intent, sub_questions harus kosong.

Pertanyaan: {question}"""

GRADE_SUB_PROMPT = """Anda adalah grader yang menilai apakah dokumen mengandung JAWABAN spesifik
untuk sub-pertanyaan berikut.

Sub-pertanyaan: {sub_question}

Dokumen:
{context}

Jawab hanya YA jika dokumen mengandung informasi konkret (angka spesifik, aturan jelas, definisi)
yang langsung menjawab sub-pertanyaan. Jawab TIDAK jika tidak.

Jawaban:"""

REWRITE_PROMPT = """You are analyzing retrieved information to find a specific answer to a user question.

Original question: {question}

The retrieved context does NOT contain the specific answer. You need to search again with a DIFFERENT approach.

Previous search queries that did NOT yield results:
{previous_queries}

IMPORTANT: Do NOT repeat any of the previous search queries. Generate a completely NEW search query that:
1. Uses DIFFERENT keywords, synonyms, or alternative phrasing
2. Includes specific terms, numbers, or technical details relevant to the question
3. Is more targeted and precise than previous attempts
4. Focuses on what is MISSING from the current context

Return ONLY the search query text, nothing else.

New search query:"""

SYNTHESIZE_PROMPT = """Anda adalah asisten QA untuk Buku Pedoman Akademik Universitas Nusa Putra.

Gunakan konteks berikut untuk menjawab pertanyaan.

ATURAN:
1. HANYA gunakan fakta yang EKSPLISIT dalam konteks.
2. DILARANG KERAS menggunakan tabel markdown. Hanya gunakan paragraf atau numbered list (1. 2. 3.) jika ada beberapa poin.
   CONTOH YANG BENAR: "Terdapat tiga kelas: Reguler, Blended Learning, dan Internasional."
   CONTOH YANG SALAH: "| Kelas | Keterangan |\n|-------|------------|"
3. Jika informasi tidak ada di konteks, tulis: "Tidak ditemukan informasi mengenai [topik]."
4. Jawab per sub-pertanyaan secara terpisah.
5. Jawab dalam Bahasa Indonesia.
6. Berikan jawaban yang informatif — jelaskan dengan kalimat utuh, jangan cuma satu kata.

Pertanyaan: {question}
Konteks: {context}

Jawaban:"""

MAX_ITERATIONS = 5


class Decomposition(BaseModel):
    """Hasil pemecahan pertanyaan menjadi sub-pertanyaan."""
    main_intent: str = Field(description="Inti pertanyaan")
    sub_questions: list[str] = Field(
        description="Sub-pertanyaan, kosong [] jika single question"
    )


class AgentState(MessagesState):
    """Extended state for the self-correcting agentic RAG graph."""
    iteration: int
    contexts: list[str]
    sources: list[dict]
    previous_queries: list[str]
    main_intent: str
    sub_questions: list[str]
    sub_answers: list[dict]
    _grade: str
    raw_chunks: list[dict]
    routing_log: list[dict]


def build_agentic_rag(retriever, llm) -> Callable:
    """Build agentic RAG pipeline using LangGraph StateGraph with self-correcting iterative retrieval.

    The agent implements:
    1. Iterative search: Can retrieve multiple times with reformulated queries
    2. Relevance evaluation: Grades whether retrieved context contains the specific answer
    3. Query reformulation: Analyzes missing information, generates targeted search queries
    4. Self-correction: Tracks previous queries to avoid repetition, refines strategy

    Args:
        retriever: ChromaDB retriever (search_kwargs={"k": 4}).
        llm: Groq ChatGroq instance. Must support tool calling.

    Returns:
        Callable that takes query string and returns dict with keys:
            - answer (str): Generated answer
            - contexts (list[str]): All retrieved document contents
            - num_steps (int): Number of graph execution steps
            - tool_calls (list[dict]): Log of tool calls made
            - iterations (int): Number of retrieval iterations
            - previous_queries (list[str]): All search queries attempted
            - main_intent (str): Core question intent (from decompose)
            - sub_questions (list[str]): Decomposed sub-questions
            - sub_answers (list[dict]): Per sub-question grading results
    """

    _last_retrieval_metadata: list[dict] = []
    _last_raw_chunks: list[dict] = []

    @tool
    def search_handbook(query: str) -> str:
        """Search the NPU academic handbook for information."""
        docs = retriever.invoke(query)
        _last_retrieval_metadata.clear()
        _last_raw_chunks.clear()
        for doc in docs:
            _last_retrieval_metadata.append({
                "header_1": doc.metadata.get("Header 1"),
                "header_2": doc.metadata.get("Header 2"),
                "header_3": doc.metadata.get("Header 3"),
            })
            _last_raw_chunks.append({
                "content": doc.page_content,
                "header_1": doc.metadata.get("Header 1"),
                "header_2": doc.metadata.get("Header 2"),
                "header_3": doc.metadata.get("Header 3"),
            })
        return "\n\n".join(doc.page_content for doc in docs)

    tool_node = ToolNode([search_handbook])

    def decompose_question(state: AgentState):
        """Decompose multi-part questions into sub-questions using structured output."""
        prompt = DECOMPOSE_PROMPT.format(question=state["messages"][0].content)
        llm_structured = llm.with_structured_output(Decomposition)
        result = llm_structured.invoke([{"role": "user", "content": prompt}])
        return {
            "main_intent": result.main_intent,
            "sub_questions": result.sub_questions,
        }

    def generate_query(state: AgentState):
        """Call the model to generate a response or decide to retrieve.

        On first iteration, uses the original question.
        On subsequent iterations, the rewritten query is already in messages.

        Prepends SYSTEM_PROMPT to ensure the model always searches first.
        """
        messages = [SystemMessage(content=SYSTEM_PROMPT)] + list(state["messages"])
        response = llm.bind_tools([search_handbook]).invoke(messages)
        return {"messages": [response]}

    def collect_contexts(state: AgentState):
        """Extract tool output from ToolMessage and accumulate contexts + sources + raw_chunks."""
        tool_result = state["messages"][-1]
        contexts = list(state.get("contexts", []))
        sources = list(state.get("sources", []))
        raw_chunks = list(state.get("raw_chunks", []))
        if hasattr(tool_result, "content") and tool_result.content:
            contexts.append(tool_result.content)
            sources.extend(_last_retrieval_metadata)
            raw_chunks.extend(_last_raw_chunks)

        # Track the search query that was used
        previous_queries = list(state.get("previous_queries", []))
        for msg in reversed(state["messages"]):
            if hasattr(msg, "tool_calls") and msg.tool_calls:
                for tc in msg.tool_calls:
                    if tc.get("name") == "search_handbook":
                        query = tc.get("args", {}).get("query", "")
                        if query and query not in previous_queries:
                            previous_queries.append(query)
                break

        return {"contexts": contexts, "sources": sources, "previous_queries": previous_queries, "raw_chunks": raw_chunks}

    def grade_sub_questions(state: AgentState):
        """Grade whether retrieved context answers each sub-question independently.

        Returns state update dict with sub_answers (incl. reasoning) and _grade
        routing key. A separate route_on_grade function reads _grade.
        """
        sub_qs = state.get("sub_questions", [])
        all_context = "\n\n".join(state.get("contexts", []))
        routing_log = list(state.get("routing_log", []))

        if not sub_qs:
            prompt = GRADE_SUB_PROMPT.format(
                sub_question=state["messages"][0].content,
                context=all_context,
            )
            response = llm.invoke([{"role": "user", "content": prompt}])
            content = response.content.strip()
            is_yes = "ya" in content.lower()
            target = "synthesize_answer" if is_yes else "rewrite_query"
            routing_log.append({
                "from": "grade_sub_questions",
                "to": target,
                "reason": "YA" if is_yes else "TIDAK — informasi tidak ditemukan",
                "iteration": state.get("iteration", 0),
            })
            return {
                "sub_answers": [{"sub_q": state["messages"][0].content, "found": is_yes, "reasoning": content}],
                "_grade": target,
                "routing_log": routing_log,
            }

        results = []
        found_any = False
        for sq in sub_qs:
            prompt = GRADE_SUB_PROMPT.format(sub_question=sq, context=all_context)
            response = llm.invoke([{"role": "user", "content": prompt}])
            content = response.content.strip()
            found = "ya" in content.lower()
            results.append({"sub_q": sq, "found": found, "reasoning": content})
            if found:
                found_any = True

        target = "synthesize_answer" if found_any else "rewrite_query"
        found_count = sum(1 for r in results if r["found"])
        total_count = len(results)
        routing_log.append({
            "from": "grade_sub_questions",
            "to": target,
            "reason": f"Sub-questions found: {found_count}/{total_count}",
            "iteration": state.get("iteration", 0),
        })

        return {
            "sub_answers": results,
            "_grade": target,
            "routing_log": routing_log,
        }

    def route_on_grade(state: AgentState) -> Literal["synthesize_answer", "rewrite_query"]:
        """Read _grade from state to determine next node after grade_sub_questions."""
        return state.get("_grade", "rewrite_query")

    def rewrite_query(state: AgentState):
        """Analyze what's missing from current context and generate a targeted search query.

        Uses previous_queries to avoid repeating similar searches.
        Generates queries with specific keywords, numbers, or alternative phrasing.
        """
        question = state["messages"][0].content
        previous_queries = state.get("previous_queries", [])
        previous_list = "\n".join(f"- {q}" for q in previous_queries) if previous_queries else "(none yet)"

        prompt = REWRITE_PROMPT.format(
            question=question,
            previous_queries=previous_list,
        )
        response = llm.invoke([{"role": "user", "content": prompt}])

        iteration = state.get("iteration", 0) + 1
        target = "generate_query" if iteration < MAX_ITERATIONS else "synthesize_answer"
        routing_log = list(state.get("routing_log", []))
        routing_log.append({
            "from": "rewrite_query",
            "to": target,
            "reason": f"Self-correction iteration {iteration}/{MAX_ITERATIONS}" if iteration < MAX_ITERATIONS else f"Max iterations ({MAX_ITERATIONS}) reached",
            "iteration": iteration,
        })

        return {
            "messages": [HumanMessage(content=response.content)],
            "iteration": iteration,
            "routing_log": routing_log,
        }

    def synthesize_answer(state: AgentState):
        """Generate an answer with strict faithfulness and partial answer support."""
        question = state["messages"][0].content
        context = "\n\n".join(state.get("contexts", []))
        prompt = SYNTHESIZE_PROMPT.format(question=question, context=context)
        response = llm.invoke([{"role": "user", "content": prompt}])
        return {"messages": [response]}

    def route_on_tool_calls(state: AgentState) -> Literal["retrieve", END]:
        """Route based on whether the model requested tool calls."""
        last_message = state["messages"][-1]
        if getattr(last_message, "tool_calls", None):
            return "retrieve"
        return END

    def route_on_iteration(state: AgentState) -> Literal["generate_query", "synthesize_answer"]:
        """Route based on iteration count — stop after MAX_ITERATIONS."""
        if state.get("iteration", 0) < MAX_ITERATIONS:
            return "generate_query"
        return "synthesize_answer"

    # Build the graph
    workflow = StateGraph(AgentState)

    workflow.add_node("decompose_question", decompose_question)
    workflow.add_node("generate_query", generate_query)
    workflow.add_node("retrieve", tool_node)
    workflow.add_node("collect_contexts", collect_contexts)
    workflow.add_node("grade_sub_questions", grade_sub_questions)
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
    workflow.add_edge("collect_contexts", "grade_sub_questions")

    workflow.add_conditional_edges(
        "grade_sub_questions",
        route_on_grade,
        {"synthesize_answer": "synthesize_answer", "rewrite_query": "rewrite_query"},
    )

    workflow.add_conditional_edges(
        "rewrite_query",
        route_on_iteration,
        {"generate_query": "generate_query", "synthesize_answer": "synthesize_answer"},
    )

    workflow.add_edge("synthesize_answer", END)

    graph = workflow.compile()

    def run(query: str) -> dict:
        initial_state = {
            "messages": [HumanMessage(content=query)],
            "iteration": 0,
            "contexts": [],
            "sources": [],
            "previous_queries": [],
            "main_intent": "",
            "sub_questions": [],
            "sub_answers": [],
            "_grade": "",
            "raw_chunks": [],
            "routing_log": [],
        }
        result = graph.invoke(initial_state)

        contexts = result.get("contexts", [])
        answer = result["messages"][-1].content if result.get("messages") else ""

        tool_calls_log = []
        for msg in result.get("messages", []):
            if hasattr(msg, "tool_calls") and msg.tool_calls:
                tool_calls_log.extend(msg.tool_calls)

        return {
            "answer": answer,
            "contexts": contexts,
            "sources": result.get("sources", []),
            "num_steps": len(result.get("messages", [])),
            "tool_calls": tool_calls_log,
            "iterations": result.get("iteration", 0),
            "previous_queries": result.get("previous_queries", []),
            "main_intent": result.get("main_intent", ""),
            "sub_questions": result.get("sub_questions", []),
            "sub_answers": result.get("sub_answers", []),
            "raw_chunks": result.get("raw_chunks", []),
            "routing_log": result.get("routing_log", []),
        }

    def stream_run(query: str) -> Generator[dict, None, None]:
        """Run the agentic RAG graph with streaming, yielding real-time updates.

        Yields StreamPart dicts from LangGraph with types:
            - "updates": state changes after each node execution
            - "messages": LLM token chunks for real-time streaming

        Args:
            query: User question string.

        Yields:
            dict with keys "type", "data" (and "ns" when using v2).
        """
        initial_state = {
            "messages": [HumanMessage(content=query)],
            "iteration": 0,
            "contexts": [],
            "sources": [],
            "previous_queries": [],
            "main_intent": "",
            "sub_questions": [],
            "sub_answers": [],
            "_grade": "",
            "raw_chunks": [],
            "routing_log": [],
        }
        for chunk in graph.stream(
            initial_state,
            stream_mode=["updates", "messages"],
            version="v2",
        ):
            yield chunk

    # Attach stream_run as attribute of run for backward compatibility.
    # Existing callers of build_agentic_rag() still receive a single Callable;
    # new callers can access stream_run via rag.stream_run(question).
    run.stream_run = stream_run

    return run


def _extract_contexts(messages) -> list[str]:
    """Extract tool output contexts from agent message history.

    Kept for backward compatibility with existing tests.
    """
    contexts = []
    for msg in messages:
        if hasattr(msg, "type") and msg.type == "tool":
            if msg.content:
                contexts.append(msg.content)
    return contexts
