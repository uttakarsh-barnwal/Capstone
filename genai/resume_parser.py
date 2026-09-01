"""
Resume text extraction.

Accepts raw bytes (as received from a FastAPI UploadFile) and a filename,
and returns the extracted plain text. Supports PDF and DOCX.
"""

import io
import pdfplumber
import docx


def extract_text_from_resume(file_bytes: bytes, filename: str) -> str:
    """
    Extract raw text from an uploaded resume file.

    Args:
        file_bytes: raw file content
        filename: original filename, used to detect file type

    Returns:
        Extracted plain text (best-effort; may be empty if extraction fails).
    """
    lower_name = filename.lower()

    if lower_name.endswith(".pdf"):
        return _extract_from_pdf(file_bytes)
    elif lower_name.endswith(".docx"):
        return _extract_from_docx(file_bytes)
    else:
        raise ValueError(f"Unsupported file type: {filename}. Please upload a PDF or DOCX.")


def _extract_from_pdf(file_bytes: bytes) -> str:
    text_chunks = []
    with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text_chunks.append(page_text)
    return "\n".join(text_chunks).strip()


def _extract_from_docx(file_bytes: bytes) -> str:
    document = docx.Document(io.BytesIO(file_bytes))
    text_chunks = [para.text for para in document.paragraphs if para.text.strip()]
    return "\n".join(text_chunks).strip()
