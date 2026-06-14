"""Conventional RAG pipeline: single retrieve → generate."""
from typing import Callable
from langsmith import traceable

SYSTEM_PROMPT = """Anda adalah asisten yang membantu menjawab pertanyaan tentang Buku Pedoman Akademik
dan Kemahasiswaan Universitas Nusa Putra. Jawab berdasarkan konteks yang diberikan.
Jika informasi tidak ada dalam konteks, katakan "Saya tidak menemukan informasi
tersebut dalam dokumen." Jawab dalam Bahasa Indonesia."""


@traceable(name="conventional_rag")
def conventional_rag(query: str, retriever, llm) -> dict:
    """Run conventional RAG pipeline.

    Args:
        query: User question string.
        retriever: ChromaDB retriever (search_kwargs={"k": 4}).
        llm: Groq ChatGroq instance.

    Returns:
        dict with keys:
            - answer (str): Generated answer
            - contexts (list[str]): Retrieved document contents
    """
    docs = retriever.invoke(query)
    contexts = [doc.page_content for doc in docs]
    sources = [
        {
            "header_1": doc.metadata.get("Header 1"),
            "header_2": doc.metadata.get("Header 2"),
            "header_3": doc.metadata.get("Header 3"),
        }
        for doc in docs
    ]
    context_text = "\n\n".join(contexts)

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"Context:\n{context_text}\n\nQuestion: {query}\n\nAnswer:"},
    ]
    response = llm.invoke(messages)

    return {"answer": response.content, "contexts": contexts, "sources": sources}
