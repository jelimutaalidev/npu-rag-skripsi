"""Ingest markdown text into ChromaDB vector store."""
import os
from dotenv import load_dotenv
from langchain_text_splitters import MarkdownHeaderTextSplitter, RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEndpointEmbeddings

load_dotenv()

COLLECTION_NAME = "npu_handbook"

CHUNKING_CONFIG = {
    "headers_to_split_on": [
        ("#", "Header 1"),
        ("##", "Header 2"),
        ("###", "Header 3"),
    ],
    "chunk_size": 1000,
    "chunk_overlap": 200,
}


def get_embeddings():
    """Get BAAI bge-m3 embeddings via HuggingFace Inference API (no local download)."""
    return HuggingFaceEndpointEmbeddings(
        model="BAAI/bge-m3",
        huggingfacehub_api_token=os.getenv("HF_TOKEN"),
    )


def ingest_markdown(markdown_text: str, persist_dir: str = "data/chroma_db") -> Chroma:
    """Split markdown by headers and store chunks in ChromaDB.

    Args:
        markdown_text: Full markdown text from LlamaParse.
        persist_dir: Directory to persist ChromaDB.

    Returns:
        Chroma vector store instance with loaded documents.
    """
    header_splitter = MarkdownHeaderTextSplitter(
        headers_to_split_on=CHUNKING_CONFIG["headers_to_split_on"]
    )
    header_docs = header_splitter.split_text(markdown_text)

    char_splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNKING_CONFIG["chunk_size"],
        chunk_overlap=CHUNKING_CONFIG["chunk_overlap"],
    )
    chunks = char_splitter.split_documents(header_docs)

    embeddings = get_embeddings()
    vector_store = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        collection_name=COLLECTION_NAME,
        persist_directory=persist_dir,
    )

    print(f"Ingested {len(chunks)} chunks into ChromaDB collection '{COLLECTION_NAME}'")
    return vector_store


def load_chroma(persist_dir: str = "data/chroma_db") -> Chroma:
    """Load existing ChromaDB collection.

    Args:
        persist_dir: Directory where ChromaDB is persisted.

    Returns:
        Chroma vector store instance.
    """
    embeddings = get_embeddings()
    return Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=embeddings,
        persist_directory=persist_dir,
    )
