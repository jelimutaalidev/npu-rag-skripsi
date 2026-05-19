import pytest
import os
from src.parse import parse_pdf_to_markdown


@pytest.mark.skipif(
    not os.getenv("LLAMA_API_KEY") and not os.getenv("LLAMA_CLOUD_API_KEY"),
    reason="No LLAMA_API_KEY",
)
def test_parse_pdf_returns_markdown():
    pdf_path = "data/raw/Buku-Pedoman-Akademik-dan-Kemahasiswaan-2025_compressed.pdf"
    result = parse_pdf_to_markdown(pdf_path)
    assert isinstance(result, str)
    assert len(result) > 1000
    assert "#" in result
