"""Public facade of importing (`container.get(ImportService)`).

Extension point: set `ImportService.text_extractor` to a `TextExtractor`.
"""

from stovie.modules.importing.application.ports import (
    MAX_TEXT_CHARS,
    ExtractionFailed,
    NoRecipeFound,
    TextExtractor,
)
from stovie.modules.importing.application.use_cases import ImportService

__all__ = ["MAX_TEXT_CHARS", "ExtractionFailed", "ImportService", "NoRecipeFound", "TextExtractor"]
