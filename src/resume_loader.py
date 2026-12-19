"""
Step 1 of the diagram: Resume (PDF) -> Extract resume text.

LangChain "document loaders" turn files into `Document` objects
(`page_content` = text, `metadata` = page number, source...).

Note: the classic `PyPDFLoader` lives in `langchain-community`, which LangChain
is sunsetting (it now prints a deprecation warning). So we do what that loader
did ourselves in a few lines with `pypdf`, and still return LangChain
`Document`s. This also shows you there is no magic inside a loader.
"""

import io

from langchain_core.documents import Document
from pypdf import PdfReader


def load_pdf_documents(source: str | bytes, source_name: str = "resume.pdf") -> list[Document]:
    """Return one LangChain Document per PDF page. `source` is a file path or raw bytes."""
    reader = PdfReader(io.BytesIO(source) if isinstance(source, bytes) else source)
    return [
        Document(page_content=page.extract_text() or "", metadata={"source": source_name, "page": i})
        for i, page in enumerate(reader.pages)
    ]


def _join(pages: list[Document]) -> str:
    text = "\n\n".join(p.page_content for p in pages).strip()
    if not text:
        # Scanned resumes are images; pypdf can't read them (you'd need OCR).
        raise ValueError("No text found in the PDF. Is it a scanned image? Try a text-based PDF.")
    return text


def extract_text_from_pdf(pdf_path: str) -> str:
    """Read a PDF from disk and return all its text."""
    return _join(load_pdf_documents(pdf_path, source_name=pdf_path))


def extract_text_from_bytes(pdf_bytes: bytes) -> str:
    """FastAPI gives us the upload as bytes, so no temp file is needed."""
    return _join(load_pdf_documents(pdf_bytes))
