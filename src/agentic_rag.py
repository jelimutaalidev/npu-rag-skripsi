"""Agentic RAG pipeline: manual agentic loop with query rewriting and multi-step retrieval."""
from typing import Callable

SYSTEM_PROMPT = """Anda adalah asisten yang membantu menjawab pertanyaan tentang Buku Pedoman Akademik
dan Kemahasiswaan Universitas Nusa Putra. Jawab berdasarkan konteks yang diberikan.
Jika informasi tidak ada dalam konteks, katakan "Saya tidak menemukan informasi
tersebut dalam dokumen." Jawab dalam Bahasa Indonesia."""

def build_agentic_rag(retriever, llm) -> Callable:
    """Build agentic RAG pipeline with manual agentic loop.
    
    This implements an agentic approach without relying on native tool calling:
    1. First retrieval with original query
    2. Query rewriting based on initial results
    3. Second retrieval with rewritten query
    4. Synthesize answer from combined context
    
    Args:
        retriever: ChromaDB retriever (search_kwargs={"k": 4}).
        llm: Groq ChatGroq instance.
    
    Returns:
        Callable that takes query string and returns dict with keys:
            - answer (str): Generated answer
            - contexts (list[str]): All retrieved document contents
    """
    def run(query: str) -> dict:
        # Step 1: Initial retrieval
        docs1 = retriever.invoke(query)
        contexts1 = [doc.page_content for doc in docs1]
        
        # Step 2: Rewrite query for better retrieval
        rewrite_prompt = [
            {"role": "system", "content": "Rewrite the following question to make it more specific for searching an academic handbook. Return ONLY the rewritten question, nothing else."},
            {"role": "user", "content": query}
        ]
        rewrite_response = llm.invoke(rewrite_prompt)
        rewritten_query = rewrite_response.content.strip()
        
        # Step 3: Second retrieval with rewritten query
        docs2 = retriever.invoke(rewritten_query)
        contexts2 = [doc.page_content for doc in docs2]
        
        # Step 4: Combine all contexts
        all_contexts = contexts1 + contexts2
        context_text = "\n\n".join(all_contexts)
        
        # Step 5: Generate answer
        answer_prompt = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Context:\n{context_text}\n\nQuestion: {query}\n\nAnswer:"}
        ]
        response = llm.invoke(answer_prompt)
        
        return {"answer": response.content, "contexts": all_contexts}
    
    return run
