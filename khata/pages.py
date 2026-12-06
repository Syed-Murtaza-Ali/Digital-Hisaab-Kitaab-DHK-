"""Turn an uploaded file into page images: a photo is one page, a PDF can be several.

PDFs (e.g. from Microsoft Lens / CamScanner / "scan to PDF") are rendered page by
page with pypdfium2, which ships ready-made wheels for Windows, Mac and Linux.
"""
from __future__ import annotations

import io

MAX_PDF_PAGES = 20
RENDER_SCALE = 2.0  # 144 dpi: handwriting stays legible; prepare_image() downsizes later


class PageError(ValueError):
    """The file could not be opened as an image or PDF."""


def is_pdf(data: bytes, filename: str = "") -> bool:
    return data[:5] == b"%PDF-" or filename.lower().endswith(".pdf")


def pdf_page_count(data: bytes) -> int:
    import pypdfium2 as pdfium
    try:
        doc = pdfium.PdfDocument(data)
    except Exception as exc:  # noqa: BLE001
        raise PageError("This PDF could not be opened (damaged or password-protected?).") from exc
    try:
        return len(doc)
    finally:
        doc.close()


def pdf_page_image(data: bytes, index: int) -> bytes:
    """Render one PDF page (0-based) to JPEG bytes."""
    import pypdfium2 as pdfium
    doc = pdfium.PdfDocument(data)
    try:
        page = doc[index]
        img = page.render(scale=RENDER_SCALE).to_pil().convert("RGB")
        page.close()
    finally:
        doc.close()
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=90)
    return buf.getvalue()


def load_pages(data: bytes, filename: str = "") -> list[bytes]:
    """All pages of a file as image bytes (photos unchanged; PDFs rendered, up to MAX_PDF_PAGES)."""
    if not is_pdf(data, filename):
        return [data]
    n = min(pdf_page_count(data), MAX_PDF_PAGES)
    return [pdf_page_image(data, i) for i in range(n)]
