"""FastAPI server for demo self-correcting RAG — bridge React frontend ke real Python backend.

Server ini adalah LAPISAN INTEGRASI terpisah. TIDAK memodifikasi:
  - src/agentic_rag.py (core skripsi)
  - src/conventional_rag.py (baseline)
  - src/evaluate.py (eval pipeline)
  - file src/ lain

Cara jalanin:
    cd .worktrees/fix-grade-sub-questions
    python demo/stream_server.py

Atau (dari root repo):
    python demo/stream_server.py
"""

import asyncio
import json
import os
import sys
import threading
import time
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

# LangSmith harus dimatiin SEBELUM import LangChain apapun
os.environ["LANGSMITH_TRACING"] = "false"
os.environ["LANGCHAIN_TRACING_V2"] = "false"

# Setup path biar import src/ bisa dari mana aja
_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
_PROJECT_ROOT = os.path.dirname(_SCRIPT_DIR)
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

load_dotenv()

# ---------------------------------------------------------------------------
# FastAPI app
# ---------------------------------------------------------------------------
app = FastAPI(title="Self-Correcting RAG — Demo Bridge")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Lazy cached components (sama persis pattern kayak evaluate.py + demo.py)
# ---------------------------------------------------------------------------
_components: dict[str, Any] | None = None
_lock = threading.Lock()


def _get_components() -> dict:
    global _components
    if _components is not None:
        return _components

    with _lock:
        if _components is not None:
            return _components

        from langchain_core.rate_limiters import InMemoryRateLimiter
        from langchain_groq import ChatGroq
        from src.agentic_rag import build_agentic_rag
        from src.conventional_rag import conventional_rag
        from src.ingest import get_embeddings, load_chroma

        rpm_limiter = InMemoryRateLimiter(
            requests_per_second=30 / 60,
            check_every_n_seconds=0.1,
            max_bucket_size=30,
        )
        llm = ChatGroq(
            model="openai/gpt-oss-120b",
            temperature=0,
            rate_limiter=rpm_limiter,
        )
        embeddings = get_embeddings()
        vector_store = load_chroma()
        retriever = vector_store.as_retriever(search_kwargs={"k": 3})
        agent_fn = build_agentic_rag(retriever, llm)

        _components = {
            "llm": llm,
            "retriever": retriever,
            "agent_fn": agent_fn,
            "conventional_rag": conventional_rag,
        }
        return _components

# ---------------------------------------------------------------------------
# Sync → async bridge: jalankan sync stream di thread, push ke asyncio.Queue
# ---------------------------------------------------------------------------
def _collect_raw_chunks(state: dict, tool_content: str) -> list[dict]:
    sources = state.get("sources", [])
    if not sources:
        return [{"content": tool_content, "header_1": "", "header_2": ""}]
    return [
        {"content": tool_content, "header_1": s.get("header_1", ""), "header_2": s.get("header_2", "")}
        for s in sources
    ]


def _run_sync_stream(
    question: str,
    queue: asyncio.Queue,
):
    """Jalankan agent stream di thread terpisah, push event ke asyncio.Queue."""
    try:
        comps = _get_components()
        agent_fn = comps["agent_fn"]
        conv_rag = comps["conventional_rag"]
        llm = comps["llm"]
        retriever = comps["retriever"]

        # 1. Baseline dulu
        conv_result = conv_rag(question, retriever, llm)
        baseline_answer = conv_result.get("answer", "")
        baseline_chunks = [
            {
                "content": conv_result["contexts"][i] if i < len(conv_result["contexts"]) else "",
                "header_1": conv_result.get("sources", [{}])[i].get("header_1", "") if i < len(conv_result.get("sources", [])) else "",
                "header_2": conv_result.get("sources", [{}])[i].get("header_2", "") if i < len(conv_result.get("sources", [])) else "",
            }
            for i in range(max(len(conv_result.get("contexts", [])), len(conv_result.get("sources", []))))
        ]

        # Skip if empty sources
        if not baseline_chunks:
            baseline_chunks = [
                {"content": c, "header_1": "", "header_2": ""}
                for c in conv_result.get("contexts", [])
            ]

        # 2. Agentic stream
        state: dict = {
            "iteration": 0,
            "contexts": [],
            "sources": [],
            "previous_queries": [],
            "main_intent": "",
            "sub_questions": [],
            "sub_answers": [],
        }
        routing_log: list[dict] = []
        raw_chunks: list[dict] = []
        answer_text = ""
        seen_nodes: set[str] = set()
        node_visit_counter: dict[str, int] = {}
        prev_tool_content: str | None = None

        def _send(event: dict):
            queue.put_nowait(event)

        raw_stream = agent_fn.stream_run(question)

        for chunk in raw_stream:
            chunk_type = chunk.get("type")
            data = chunk.get("data", {})

            if chunk_type == "updates" and isinstance(data, dict):
                for node_name, node_state in data.items():
                    if not isinstance(node_state, dict):
                        continue

                    # Track jumlah kunjungan per node (untuk loop detection)
                    node_visit_counter[node_name] = node_visit_counter.get(node_name, 0) + 1
                    visit_key = node_visit_counter[node_name]
                    is_first_visit_ever = visit_key == 1

                    # Emit node_start
                    if is_first_visit_ever:
                        _send({"type": "node_start", "node": node_name})

                    # Update state accumulation
                    state.update(node_state)

                    # Collect tool content for raw_chunks
                    if node_name == "retrieve":
                        messages = node_state.get("messages", [])
                        if messages:
                            last_msg = messages[-1]
                            if hasattr(last_msg, "content") and isinstance(last_msg.content, str) and last_msg.content:
                                prev_tool_content = last_msg.content

                    # Build routing_log dari grade_sub_questions
                    if node_name == "grade_sub_questions":
                        route_to = node_state.get("_grade", "rewrite_query")
                        routing_log.append({
                            "iteration": state.get("iteration", 0) + 1,
                            "from": "grade_sub_questions",
                            "to": route_to,
                            "reason": (
                                "Semua sub-pertanyaan terjawab dari konteks."
                                if route_to == "synthesize_answer"
                                else "Ada sub-pertanyaan yang belum terjawab, perlu iterasi ulang."
                            ),
                        })

                    # Emit node_end dengan data yang sudah dibersihkan
                    clean_data = _clean_node_data(node_name, node_state)
                    _send({
                        "type": "node_end",
                        "node": node_name,
                        "duration": 0,
                        "data": clean_data,
                    })

            elif chunk_type == "messages":
                if isinstance(data, (tuple, list)) and len(data) == 2:
                    msg, meta = data
                    content = getattr(msg, "content", "")
                    if isinstance(content, str) and content:
                        answer_text += content
                        _send({"type": "token", "text": content})

        # Build raw_chunks dari sources state
        for src in state.get("sources", []):
            if isinstance(src, dict):
                raw_chunks.append({
                    "content": "",
                    "header_1": src.get("header_1", ""),
                    "header_2": src.get("header_2", ""),
                })
        # Isi content dari contexts (tiap context untuk tiap sumber, best-effort)
        contexts = state.get("contexts", [])
        for i, ctx in enumerate(contexts):
            if i < len(raw_chunks) and isinstance(ctx, str):
                raw_chunks[i]["content"] = ctx

        # Final state
        final_state = {
            "answer": answer_text,
            "baseline_answer": baseline_answer,
            "baseline_chunks": baseline_chunks,
            "sources": [
                {"header_1": s.get("header_1", ""), "header_2": s.get("header_2", "")}
                for s in state.get("sources", [])
                if isinstance(s, dict)
            ],
            "iterations": state.get("iteration", 0),
            "previous_queries": state.get("previous_queries", []),
            "main_intent": state.get("main_intent", ""),
            "sub_questions": state.get("sub_questions", []),
            "sub_answers": state.get("sub_answers", []),
            "raw_chunks": raw_chunks,
            "routing_log": routing_log,
            "total_duration": 0,
        }

        _send({"type": "complete", "state": final_state})

    except Exception as e:
        _send({"type": "error", "message": str(e)})
    finally:
        queue.put_nowait(None)


def _clean_node_data(node_name: str, state_update: dict) -> dict:
    """Buang objek non-JSON (Message objects) dari state update."""
    result = {}
    for k, v in state_update.items():
        if k == "messages":
            continue
        if k == "_grade":
            continue
        if isinstance(v, (str, int, float, bool, list, dict)) or v is None:
            result[k] = v
    return result


async def _event_stream(question: str):
    """Async generator: ambil event dari queue (diisi oleh sync thread) → yield SSE."""
    queue: asyncio.Queue = asyncio.Queue()

    thread = threading.Thread(
        target=_run_sync_stream,
        args=(question, queue),
        daemon=True,
    )
    thread.start()

    while True:
        event = await queue.get()
        if event is None:
            break
        yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------
@app.get("/api/stream")
async def stream_agentic(question: str = Query(..., description="Pertanyaan untuk dijawab")):
    """Streaming SSE endpoint — kirim event real-time dari agent execution."""
    return StreamingResponse(
        _event_stream(question),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@app.get("/api/questions")
async def get_questions():
    """Return daftar pertanyaan eval."""
    import json as _json
    q_path = os.path.join(_PROJECT_ROOT, "data", "eval", "eval_questions.jsonl")
    questions: list[str] = []
    if os.path.exists(q_path):
        with open(q_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        data = _json.loads(line)
                        if "question" in data:
                            questions.append(data["question"])
                    except _json.JSONDecodeError:
                        pass
    return {"questions": questions}


@app.get("/api/health")
async def health():
    return {"status": "ok", "components_loaded": _components is not None}


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import uvicorn
    print("Starting Self-Correcting RAG Demo Bridge...")
    print(f"  API docs: http://localhost:8000/docs")
    print(f"  Stream endpoint: http://localhost:8000/api/stream?question=...")
    uvicorn.run(app, host="0.0.0.0", port=8000)
