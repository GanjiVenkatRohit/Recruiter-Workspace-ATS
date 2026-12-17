from io import BytesIO

from docx import Document

from app.shared.exceptions import AppError


def extract_text_from_docx(data: bytes) -> str:
    """Extract plain text from DOCX paragraphs and tables using python-docx."""
    try:
        document = Document(BytesIO(data))
    except Exception as exc:
        raise AppError(
            message="The uploaded DOCX file is corrupted or unreadable.",
            status_code=422,
            code="invalid_docx",
        ) from exc

    chunks: list[str] = []
    for paragraph in document.paragraphs:
        text = paragraph.text.strip()
        if text:
            chunks.append(text)

    for table in document.tables:
        for row in table.rows:
            row_cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if row_cells:
                chunks.append(" | ".join(dict.fromkeys(row_cells)))

    return "\n".join(chunks).strip()
