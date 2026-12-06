"""FastAPI server — bridge React frontend ke real Python backend (worktree version).

Server ini adalah LAPISAN INTEGRASI terpisah. TIDAK memodifikasi file src/ apapun.
Data dan kode diambil dari worktree `.worktrees/fix-grade-sub-questions`.

Cara jalanin:
    cd .worktrees/fix-grade-sub-questions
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

# LangSmith HARUS dimatiin SEBELUM import LangChain
os.environ["LANGSMITH_TRACING"] = "false"
os.environ["LANGCHAIN_TRACING_V2"] = "false"

# Setup path — worktree punya src/ sendiri
_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
_PROJECT_ROOT = os.path.dirname(_SCRIPT_DIR)
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

os.chdir(str(_PROJECT_ROOT))
load_dotenv()

# Import FastAPI setelah path & env setup
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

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
# Lazy cached components — pattern persis kayak _full_eval_final.py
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
        from src.ingest import get_embeddings, load_chroma
        from src.conventional_rag import conventional_rag
        from demo.replay import build_chunk_index, load_recorded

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

        # Build agent dari worktree's agentic_rag.py (punya raw_chunks, routing_log, reasoning)
        from src.agentic_rag import build_agentic_rag
        agent_fn = build_agentic_rag(retriever, llm)

        # Recorded thesis results — dipakai utk REPLAY pertanyaan demo supaya hasilnya
        # SELALU konsisten dgn eksperimen (LLM live non-deterministik). Free-form
        # questions tetap jalan live.
        results_path = os.path.join(_PROJECT_ROOT, "data", "results", "results_FINAL.json")
        phase1_path = os.path.join(_PROJECT_ROOT, "data", "results", "results_FINAL_phase1.json")
        recorded = {}
        chunk_index = {}
        if os.path.exists(results_path):
            recorded = load_recorded(
                results_path,
                phase1_path if os.path.exists(phase1_path) else None,
            )
            try:
                chunk_index = build_chunk_index(
                    vector_store.get(include=["documents", "metadatas"])
                )
            except Exception as exc:
                print(f"[warn] chunk index build failed: {exc}")

        _components = {
            "llm": llm,
            "retriever": retriever,
            "agent_fn": agent_fn,
            "conventional_rag": conventional_rag,
            "recorded": recorded,
            "chunk_index": chunk_index,
        }
        return _components


# ---------------------------------------------------------------------------
# Sync → async bridge
# ---------------------------------------------------------------------------
def _run_sync_stream(
    question: str,
    queue: asyncio.Queue,
):
    """Jalankan agent stream di thread terpisah, push event ke queue."""
    try:
        comps = _get_components()
        agent_fn = comps["agent_fn"]
        conv_rag = comps["conventional_rag"]
        retriever = comps["retriever"]

        def _send(event: dict):
            queue.put_nowait(event)

        # REPLAY PATH — pertanyaan yang ada di results_FINAL.json ditampilkan dari
        # hasil terekam (deterministik, konsisten dgn eksperimen). LLM live tidak
        # dipanggil. Pertanyaan bebas/lainnya tetap live di bawah.
        from demo.replay import build_final_state, build_replay_events, find_recorded

        recorded = comps.get("recorded", {})
        if recorded:
            entry = find_recorded(recorded, question)
            if entry is not None:
                final_state = build_final_state(entry, comps.get("chunk_index", {}))
                for ev in build_replay_events(final_state):
                    _send(ev)
                return

        # 1. Baseline — jalankan conventional RAG dulu
        conv_result = conv_rag(question, retriever, comps["llm"])
        baseline_answer = conv_result.get("answer", "")
        conv_contexts = conv_result.get("contexts", [])
        conv_sources = conv_result.get("sources", [])
        baseline_chunks = [
            {
                "content": conv_contexts[i] if i < len(conv_contexts) else "",
                "header_1": conv_sources[i].get("header_1", "") if i < len(conv_sources) else "",
                "header_2": conv_sources[i].get("header_2", "") if i < len(conv_sources) else "",
            }
            for i in range(max(len(conv_contexts), len(conv_sources))) if i < len(conv_contexts) or i < len(conv_sources)
        ]

        # 2. Agentic — stream real-time
        state: dict = {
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
        answer_text = ""
        seen_nodes: dict[str, int] = {}

        raw_stream = agent_fn.stream_run(question)

        for chunk in raw_stream:
            chunk_type = chunk.get("type")
            data = chunk.get("data", {})

            if chunk_type == "updates" and isinstance(data, dict):
                for node_name, node_state in data.items():
                    if not isinstance(node_state, dict):
                        continue

                    # Track visit count untuk node_start detection
                    seen_nodes[node_name] = seen_nodes.get(node_name, 0) + 1
                    is_first = seen_nodes[node_name] == 1

                    if is_first:
                        _send({"type": "node_start", "node": node_name})

                    # Accumulate list fields instead of replacing
                    for k, v in node_state.items():
                        if isinstance(v, list) and k in state and isinstance(state[k], list):
                            state[k].extend(v)
                        else:
                            state[k] = v

                    # Tangkap jawaban dari synthesize_answer
                    if node_name == "synthesize_answer":
                        synth_msgs = node_state.get("messages", [])
                        for m in synth_msgs:
                            if hasattr(m, "content") and isinstance(m.content, str) and m.content:
                                state["_synthesized_answer"] = m.content

                    # node_end — kirim data yg sudah dibersihkan dari objek Message
                    clean_data = {}
                    for k, v in node_state.items():
                        if k in ("messages", "_grade", "ns"):
                            continue
                        try:
                            json.dumps(v)
                            clean_data[k] = v
                        except (TypeError, OverflowError):
                            continue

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
                    node_name_meta = meta.get("langgraph_node") if isinstance(meta, dict) else None
                    if isinstance(content, str) and content:
                        if node_name_meta == "synthesize_answer":
                            # Send node_start before first token (updates chunk arrives after all tokens)
                            if node_name_meta not in seen_nodes:
                                seen_nodes[node_name_meta] = 1
                                _send({"type": "node_start", "node": node_name_meta})
                            answer_text += content
                            _send({"type": "token", "text": content})

        # Final answer — ambil dari state synthesize_answer, bukan dari tokens
        final_answer = state.get("_synthesized_answer", "") or answer_text

        # Final state — pake state yg sudah diakumulasi dari stream
        sources_deduped = []
        seen_src = set()
        for s in state.get("sources", []):
            if isinstance(s, dict):
                key = (s.get("header_1"), s.get("header_2"))
                if key not in seen_src:
                    seen_src.add(key)
                    sources_deduped.append({
                        "header_1": s.get("header_1", ""),
                        "header_2": s.get("header_2", ""),
                    })

        # Ambil jawaban akhir dari final messages
        final_answer = answer_text

        final_state = {
            "answer": final_answer,
            "baseline_answer": baseline_answer,
            "baseline_chunks": baseline_chunks,
            "sources": sources_deduped,
            "iterations": state.get("iteration", 0),
            "previous_queries": state.get("previous_queries", []),
            "main_intent": state.get("main_intent", ""),
            "sub_questions": state.get("sub_questions", []),
            "sub_answers": state.get("sub_answers", []),
            "raw_chunks": state.get("raw_chunks", []),
            "routing_log": state.get("routing_log", []),
            "total_duration": 0,
        }

        _send({"type": "complete", "state": final_state})

    except Exception as e:
        import traceback
        _send({"type": "error", "message": f"{type(e).__name__}: {e}"})
        traceback.print_exc()
    finally:
        queue.put_nowait(None)


async def _event_stream(question: str):
    """Async generator: ambil event dari queue → yield SSE."""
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
    """Streaming SSE — kirim event real-time dari agent execution."""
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
    import sys
    port = 8767
    if len(sys.argv) > 1 and sys.argv[1].isdigit():
        port = int(sys.argv[1])
    import uvicorn
    print("=" * 60)
    print("  Self-Correcting RAG — Demo Bridge Server")
    print("=" * 60)
    print(f"  Worktree : {_PROJECT_ROOT}")
    print(f"  API docs : http://localhost:{port}/docs")
    print(f"  Stream   : http://localhost:{port}/api/stream?question=...")
    print(f"  Health   : http://localhost:{port}/api/health")
    print("=" * 60)
    uvicorn.run(app, host="0.0.0.0", port=port)
