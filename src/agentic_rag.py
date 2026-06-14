"""Agentic RAG pipeline: Self-Correcting Agent with Iterative Retrieval using LangGraph StateGraph.

This implements the thesis requirement of "Self-Correcting Agent dengan Iterative Retrieval" with:
1. Iterative search (multiple retrieval rounds with strategic query reformulation)
2. Relevance evaluation (grade whether retrieved context contains the answer)
3. Query reformulation (analyze what's missing, generate targeted search queries)
4. Self-correction (refine approach based on retrieval feedback, avoid repeating queries)

Graph structure:
    START -> generate_query -> retrieve -> collect_contexts -> grade_documents
                                                              ├─ "yes" -> generate_answer -> END
                                                              └─ "no"  -> rewrite_query -> generate_query (loop, max 3)
"""
from typing import Callable, Literal
from langchain.tools import tool
from langchain_core.messages import HumanMessage
from langgraph.graph import StateGraph, MessagesState, START, END
from langgraph.prebuilt import ToolNode


SYSTEM_PROMPT = """Anda adalah asisten yang membantu menjawab pertanyaan tentang Buku Pedoman Akademik
dan Kemahasiswaan Universitas Nusa Putra. Jawab berdasarkan konteks yang diberikan.
Jika informasi tidak ada dalam konteks, katakan "Saya tidak menemukan informasi
tersebut dalam dokumen." Jawab dalam Bahasa Indonesia."""

GRADE_PROMPT = """You are a grader assessing whether the retrieved document CONTAINS THE ANSWER to the user question.

Here is the retrieved document:
{context}

Here is the user question:
{question}

Grade 'yes' ONLY if the document contains specific, concrete information that directly answers the question
(e.g., exact numbers, specific rules, clear definitions).
Grade 'no' if the document is related but does NOT contain the specific answer.

Score:"""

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

GENERATE_PROMPT = """You are an assistant for question-answering tasks.
Use the following pieces of retrieved context to answer the question.
If you don't know the answer, just say that you don't know.
Use three sentences maximum and keep the answer concise.

Question: {question}
Context: {context}

Answer:"""

MAX_ITERATIONS = 3


class AgentState(MessagesState):
    """Extended state for the self-correcting agentic RAG graph."""
    iteration: int
    contexts: list[str]
    sources: list[dict]
    previous_queries: list[str]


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
    """

    _last_retrieval_metadata: list[dict] = []

    @tool
    def search_handbook(query: str) -> str:
        """Search the NPU academic handbook for information."""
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

    def generate_query(state: AgentState):
        """Call the model to generate a response or decide to retrieve.

        On first iteration, uses the original question.
        On subsequent iterations, the rewritten query is already in messages.
        """
        messages = state["messages"]
        response = llm.bind_tools([search_handbook]).invoke(messages)
        return {"messages": [response]}

    def collect_contexts(state: AgentState):
        """Extract tool output from ToolMessage and accumulate contexts + sources."""
        tool_result = state["messages"][-1]
        contexts = list(state.get("contexts", []))
        sources = list(state.get("sources", []))
        if hasattr(tool_result, "content") and tool_result.content:
            contexts.append(tool_result.content)
            sources.extend(_last_retrieval_metadata)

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

        return {"contexts": contexts, "sources": sources, "previous_queries": previous_queries}

    def grade_documents(state: AgentState) -> Literal["generate_answer", "rewrite_query"]:
        """Determine whether the retrieved context contains the ANSWER to the question.

        Uses text-based grading since gpt-oss-120b does not support structured output.
        Grades 'yes' only if the context contains specific, concrete information that
        directly answers the question — not just related content.
        """
        question = state["messages"][0].content
        context = state["messages"][-1].content

        prompt = GRADE_PROMPT.format(question=question, context=context)
        response = llm.invoke([{"role": "user", "content": prompt}])
        score = response.content.strip().lower()

        if "yes" in score:
            return "generate_answer"
        else:
            return "rewrite_query"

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
        return {
            "messages": [HumanMessage(content=response.content)],
            "iteration": iteration,
        }

    def generate_answer(state: AgentState):
        """Generate an answer based on the original question and retrieved context."""
        question = state["messages"][0].content
        context = state["messages"][-1].content
        prompt = GENERATE_PROMPT.format(question=question, context=context)
        response = llm.invoke([{"role": "user", "content": prompt}])
        return {"messages": [response]}

    def route_on_tool_calls(state: AgentState) -> Literal["retrieve", END]:
        """Route based on whether the model requested tool calls."""
        last_message = state["messages"][-1]
        if getattr(last_message, "tool_calls", None):
            return "retrieve"
        return END

    def route_on_iteration(state: AgentState) -> Literal["generate_query", "generate_answer"]:
        """Route based on iteration count — stop after MAX_ITERATIONS."""
        if state.get("iteration", 0) < MAX_ITERATIONS:
            return "generate_query"
        return "generate_answer"

    # Build the graph
    workflow = StateGraph(AgentState)

    workflow.add_node("generate_query", generate_query)
    workflow.add_node("retrieve", tool_node)
    workflow.add_node("collect_contexts", collect_contexts)
    workflow.add_node("rewrite_query", rewrite_query)
    workflow.add_node("generate_answer", generate_answer)

    workflow.add_edge(START, "generate_query")

    workflow.add_conditional_edges(
        "generate_query",
        route_on_tool_calls,
        {"retrieve": "retrieve", END: END},
    )

    workflow.add_edge("retrieve", "collect_contexts")

    workflow.add_conditional_edges(
        "collect_contexts",
        grade_documents,
        {"generate_answer": "generate_answer", "rewrite_query": "rewrite_query"},
    )

    workflow.add_conditional_edges(
        "rewrite_query",
        route_on_iteration,
        {"generate_query": "generate_query", "generate_answer": "generate_answer"},
    )

    workflow.add_edge("generate_answer", END)

    graph = workflow.compile()

    def run(query: str) -> dict:
        initial_state = {
            "messages": [HumanMessage(content=query)],
            "iteration": 0,
            "contexts": [],
            "sources": [],
            "previous_queries": [],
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
        }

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
