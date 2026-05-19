"""Agentic RAG pipeline: create_agent with retriever tool."""
from typing import Callable
from langchain.agents import create_agent
from langchain.tools import tool

SYSTEM_PROMPT = """Anda adalah asisten yang membantu menjawab pertanyaan tentang Buku Pedoman Akademik
dan Kemahasiswaan Universitas Nusa Putra. Jawab berdasarkan konteks yang diberikan.
Jika informasi tidak ada dalam konteks, katakan "Saya tidak menemukan informasi
tersebut dalam dokumen." Jawab dalam Bahasa Indonesia."""


def extract_contexts_from_messages(messages) -> list[str]:
    """Extract all tool output contexts from agent message history."""
    contexts = []
    for msg in messages:
        if hasattr(msg, "type") and msg.type == "tool":
            if msg.content:
                contexts.append(msg.content)
    return contexts


def build_agentic_rag(retriever, llm) -> Callable:
    """Build agentic RAG pipeline with retriever tool.

    Args:
        retriever: ChromaDB retriever (search_kwargs={"k": 4}).
        llm: Groq ChatGroq instance.

    Returns:
        Callable that takes query string and returns dict with keys:
            - answer (str): Generated answer
            - contexts (list[str]): All retrieved document contents across tool calls
    """
    @tool
    def search_handbook(query: str) -> str:
        """Search the NPU academic handbook for information."""
        docs = retriever.invoke(query)
        return "\n\n".join(doc.page_content for doc in docs)

    agent = create_agent(
        model=llm,
        tools=[search_handbook],
        system_prompt=SYSTEM_PROMPT,
    )

    def run(query: str) -> dict:
        result = agent.invoke({"messages": [{"role": "user", "content": query}]})
        contexts = extract_contexts_from_messages(result["messages"])
        return {"answer": result["messages"][-1].content, "contexts": contexts}

    return run
