"""Image validation and re-encoding with Pillow (SPEC 8.1): type by magic bytes, EXIF applied then dropped."""

from __future__ import annotations

import io
from dataclasses import dataclass

from PIL import Image, ImageOps

from stovie.platform.kernel.errors import ValidationFailed

MAX_PIXELS = 50_000_000
MAX_EDGE = 2048
Image.MAX_IMAGE_PIXELS = MAX_PIXELS  # decompression bomb guard (Pillow raises at 2x)

_HEIC_BRANDS = {b"heic", b"heix", b"hevc", b"hevx", b"heim", b"heis", b"mif1", b"msf1"}
_TYPES_MSG = "Dieses Dateiformat wird nicht unterstützt. Erlaubt sind JPEG, PNG und WebP."
# shortcut: HEIC needs pillow-heif (extra dependency); reject with a hint, add the decoder when asked for
_HEIC_MSG = "HEIC-Bilder werden noch nicht unterstützt. Bitte als JPEG oder PNG hochladen."


@dataclass(frozen=True)
class ProcessedImage:
    data: bytes
    mime: str
    width: int
    height: int


def sniff(data: bytes) -> str | None:
    if data[:3] == b"\xff\xd8\xff":
        return "jpeg"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    if data[4:8] == b"ftyp" and data[8:12] in _HEIC_BRANDS:
        return "heic"
    return None


class PillowImageProcessor:
    def process(self, data: bytes, *, square: int | None = None) -> ProcessedImage:
        """`square`: cut to the middle and scale to this edge length."""
        kind = sniff(data)
        if kind == "heic":
            raise ValidationFailed(_HEIC_MSG, code="image_heic_unsupported")
        if kind is None:
            raise ValidationFailed(_TYPES_MSG, code="image_type_unsupported")
        try:
            with Image.open(io.BytesIO(data)) as src:
                if src.width * src.height > MAX_PIXELS:
                    raise ValidationFailed("Das Bild hat zu viele Pixel.", code="image_too_large")
                src.load()
                im = ImageOps.exif_transpose(src)
            has_alpha = "A" in im.getbands() or "transparency" in im.info
            im = im.convert("RGBA" if has_alpha else "RGB")
            if square:
                edge = min(square, im.width, im.height)  # only ever scale down
                im = ImageOps.fit(im, (edge, edge), Image.Resampling.LANCZOS)
            else:
                im.thumbnail((MAX_EDGE, MAX_EDGE), Image.Resampling.LANCZOS)
            im.info = {}  # nothing (EXIF, ICC, XMP) is carried into the new file
            out = io.BytesIO()
            im.save(out, "WEBP", quality=85)
        except ValidationFailed:
            raise
        except Exception as exc:  # corrupt, truncated or hostile files: all the same to the user
            raise ValidationFailed("Das Bild konnte nicht gelesen werden.", code="image_invalid") from exc
        return ProcessedImage(out.getvalue(), "image/webp", im.width, im.height)
