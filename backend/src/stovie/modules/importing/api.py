"""Public facade of importing (`container.get(ImportService)`).

Extension point: set `ImportService.text_extractor` to a `ModelExtractor`.
"""

from stovie.modules.importing.application.ports import (
    MAX_IMPORT_IMAGES,
    MAX_TEXT_CHARS,
    ExtractionFailed,
    ModelExtractor,
    NoRecipeFound,
    NoVisionModel,
)
from stovie.modules.importing.application.use_cases import ImportService

__all__ = [
    "MAX_IMPORT_IMAGES",
    "MAX_TEXT_CHARS",
    "ExtractionFailed",
    "ImportService",
    "ModelExtractor",
    "NoRecipeFound",
    "NoVisionModel",
]
