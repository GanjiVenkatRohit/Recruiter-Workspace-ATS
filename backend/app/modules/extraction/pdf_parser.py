import fitz

from app.shared.exceptions import AppError


def extract_text_from_pdf(data: bytes) -> str:
    """Extract plain text from PDF bytes using PyMuPDF."""
    try:
        doc = fitz.open(stream=data, filetype="pdf")
    except Exception as exc:
        raise AppError(
            message="The uploaded PDF file is corrupted or unreadable.",
            status_code=422,
            code="invalid_pdf",
        ) from exc

    try:
        if doc.needs_pass:
            raise AppError(
                message="Password-protected PDF files are not supported. Please upload an unlocked PDF.",
                status_code=422,
                code="encrypted_pdf",
            )
        pages = [page.get_text("text") for page in doc]
    finally:
        doc.close()

    return "\n".join(pages).strip()
