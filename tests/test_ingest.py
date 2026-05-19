import pytest
import os
import tempfile
import shutil
from src.ingest import ingest_markdown


def test_ingest_creates_collection():
    """Test that ingest creates a ChromaDB collection and returns document count."""
    test_markdown = """# Chapter 1
Some content here.

## Section 1.1
More content in this section.

### Subsection 1.1.1
Even more specific content.
"""
    tmpdir = tempfile.mkdtemp()
    try:
        vector_store = ingest_markdown(test_markdown, persist_dir=tmpdir)
        assert vector_store._collection.count() >= 1  # At least one chunk
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)
