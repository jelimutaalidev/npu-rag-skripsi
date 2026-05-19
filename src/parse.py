"""Parse PDF to markdown using LlamaParse (LlamaCloud v2 SDK)."""
import os
import asyncio
from dotenv import load_dotenv
from llama_cloud import AsyncLlamaCloud
from llama_cloud.types.parsing_create_params import (
    OutputOptions,
    OutputOptionsMarkdown,
    OutputOptionsMarkdownTables,
    ProcessingOptions,
    ProcessingOptionsAutoModeConfiguration,
    ProcessingOptionsAutoModeConfigurationParsingConf,
)

load_dotenv()

NPU_PARSING_INSTRUCTION = """
Dokumen ini adalah Buku Pedoman Akademik dan Kemahasiswaan Universitas Nusa Putra.
Patuhi instruksi ekstraksi berikut dengan ketat:
1. ABAIKAN HEADER DAN FOOTER: Jangan mengekstrak teks "ACADEMIC AND STUDENT AFFAIRS HANDBOOK", "BUKU PEDOMAN AKADEMIK DAN KEMAHASISWAAN", "Nusa Putra UNIVERSITY", atau nomor halaman.
2. FORMAT DWIBAHASA: Dokumen ini ditulis dalam Bahasa Indonesia dan Bahasa Inggris. Jaga agar paragraf terjemahannya tetap berdekatan dan terstruktur rapi.
3. STRUKTUR HIERARKI (MARKDOWN): 
   - Jadikan "CHAPTER / BAB" sebagai header level 1 (#).
   - Jadikan sub-bab (misal 2.1, 2.2) sebagai header level 2 (##).
   - Jadikan sub-sub-bab (misal 2.2.7.1, 2.2.7.2) sebagai header level 3 (###).
4. TABEL: Ekstrak tabel matriks ujian, skala nilai, dan beban SKS secara sempurna menjadi tabel Markdown.
"""


def parse_pdf_to_markdown(pdf_path: str) -> str:
    """Parse PDF to markdown using LlamaParse with NPU-specific instructions.

    Args:
        pdf_path: Path to the PDF file.

    Returns:
        Full markdown text of the parsed document.
    """
    api_key = os.getenv("LLAMA_CLOUD_API_KEY") or os.getenv("LLAMA_API_KEY")
    if not api_key:
        raise ValueError("LLAMA_API_KEY or LLAMA_CLOUD_API_KEY not set in environment")

    return asyncio.run(_parse_async(pdf_path, api_key))


async def _parse_async(pdf_path: str, api_key: str) -> str:
    client = AsyncLlamaCloud(api_key=api_key)

    file_obj = await client.files.create(file=pdf_path, purpose="parse")

    result = await client.parsing.parse(
        file_id=file_obj.id,
        tier="agentic",
        version="latest",
        expand=["markdown"],
        output_options=OutputOptions(
            markdown=OutputOptionsMarkdown(
                tables=OutputOptionsMarkdownTables(output_tables_as_markdown=True)
            )
        ),
        processing_options=ProcessingOptions(
            auto_mode_configuration=[ProcessingOptionsAutoModeConfiguration(
                parsing_conf=ProcessingOptionsAutoModeConfigurationParsingConf(
                    high_res_ocr=True,
                    outlined_table_extraction=True,
                    custom_prompt=NPU_PARSING_INSTRUCTION,
                )
            )]
        ),
    )

    return "\n\n".join(page.markdown for page in result.markdown.pages)
