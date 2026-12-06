"""Generate LangGraph visualization for agentic RAG pipeline."""
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from langchain_core.runnables.graph import CurveStyle, MermaidDrawMethod, NodeStyles
from src.agentic_rag import build_agentic_rag
from src.ingest import get_embeddings, load_chroma
from langchain_groq import ChatGroq

# Load components
embeddings = get_embeddings()
vectorstore = load_chroma(embeddings)
retriever = vectorstore.as_retriever(search_kwargs={"k": 3})

llm = ChatGroq(model="openai/gpt-oss-120b", temperature=0)

# Build graph
agent_fn = build_agentic_rag(retriever, llm)

# Get the compiled graph
graph = agent_fn.graph

# Generate PNG
print("Generating graph visualization...")
png_data = graph.get_graph().draw_mermaid_png(
    curve_style=CurveStyle.LINEAR,
    node_colors=NodeStyles(
        first="#ffdfba",   # Start node
        last="#baffc9",    # End node
        default="#fad7de"  # Default nodes
    ),
    wrap_label_n_words=9,
)

# Save to file
output_path = os.path.join(os.path.dirname(__file__), "verify", "graph_visualization.png")
with open(output_path, "wb") as f:
    f.write(png_data)

print(f"Graph saved to: {output_path}")
