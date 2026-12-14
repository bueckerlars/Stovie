"""PdfReader on pypdfium2 (Apache-2.0/BSD; PyMuPDF would be AGPL). Runs in the worker only."""

from __future__ import annotations

import io
from collections.abc import Iterator

from stovie.modules.importing.application.ports import MAX_PDF_PAGES
from stovie.platform.kernel.errors import ValidationFailed

RENDER_EDGE = 1600  # px, long edge of a rendered page: enough for a model to read print and handwriting
_BROKEN = "Das PDF konnte nicht gelesen werden."


class PdfiumReader:
    def pages(self, data: bytes) -> Iterator[tuple[str, bytes]]:
        # Imported here: the API process never reads PDFs, so it never loads PDFium.
        import pypdfium2 as pdfium  # type: ignore[import-untyped]

        try:
            pdf = pdfium.PdfDocument(data)
        except pdfium.PdfiumError as e:
            if e.err_code == pdfium.raw.FPDF_ERR_PASSWORD:
                detail = "Das PDF ist passwortgeschützt. Bitte ohne Passwort hochladen."
                raise ValidationFailed(detail, code="pdf_encrypted") from None
            raise ValidationFailed(_BROKEN, code="pdf_invalid") from None
        try:
            if not 1 <= len(pdf) <= MAX_PDF_PAGES:
                detail = f"Das PDF muss 1 bis {MAX_PDF_PAGES} Seiten haben."
                raise ValidationFailed(detail, code="pdf_too_many_pages")
            for i in range(len(pdf)):  # one page in memory at a time
                page = pdf[i]
                try:
                    textpage = page.get_textpage()
                    text = textpage.get_text_range().replace("\r\n", "\n")
                    textpage.close()
                    bitmap = page.render(scale=RENDER_EDGE / max(page.get_size()))
                    out = io.BytesIO()
                    bitmap.to_pil().save(out, "JPEG", quality=90)
                    bitmap.close()
                except pdfium.PdfiumError:
                    raise ValidationFailed(_BROKEN, code="pdf_invalid") from None
                finally:
                    page.close()
                yield text, out.getvalue()
        finally:
            pdf.close()
