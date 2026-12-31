import io

import pypdfium2 as pdfium
import pytest
from PIL import Image

from stovie.modules.importing.adapters.outbound.pdf import RENDER_EDGE, PdfiumReader
from stovie.platform.kernel.errors import ValidationFailed
from test_importing_extractor import FIX


def read(data):
    return list(PdfiumReader().pages(data))


def blank_pdf(pages):
    doc = pdfium.PdfDocument.new()
    for _ in range(pages):
        doc.new_page(595, 842)
    out = io.BytesIO()
    doc.save(out)
    return out.getvalue()


def test_text_layer_and_rendered_page():
    ((text, image),) = read((FIX / "text.pdf").read_bytes())
    assert text.startswith("Linsensuppe\nZutaten:\n250 g Linsen") and len(text) > 200
    with Image.open(io.BytesIO(image)) as im:
        assert im.format == "JPEG" and max(im.size) == RENDER_EDGE


def test_a_scan_has_no_text():
    ((text, image),) = read((FIX / "scanned.pdf").read_bytes())
    assert text.strip() == "" and image[:3] == b"\xff\xd8\xff"


def test_page_limit():
    assert len(read(blank_pdf(10))) == 10
    with pytest.raises(ValidationFailed) as e:
        read(blank_pdf(11))
    assert e.value.code == "pdf_too_many_pages"


def test_broken_and_password_protected():
    with pytest.raises(ValidationFailed) as e:
        read(b"%PDF-1.4 kaputt")
    assert e.value.code == "pdf_invalid"
    # A standard security handler whose user password is not empty.
    encrypt = (
        b"/Encrypt << /Filter /Standard /V 1 /R 2 /O <" + b"00" * 32 + b"> /U <" + b"11" * 32 + b"> /P -4 >>"
    )
    ids = b" /ID [<00112233445566778899aabbccddeeff> <00112233445566778899aabbccddeeff>]"
    data = (FIX / "text.pdf").read_bytes().replace(b"/Root 1 0 R", b"/Root 1 0 R " + encrypt + ids)
    with pytest.raises(ValidationFailed) as e:
        read(data)
    assert e.value.code == "pdf_encrypted" and "passwortgeschützt" in e.value.detail
