"""What each model in `MODEL_SPECIFICATION` can do (SPEC 5.5). Stdlib only: runs in every process."""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence

# Model names that read images. Matched at the start of the entry or after its provider prefix, so
# "gemini-x", "google/gemini-x" and "openrouter/google/gemini-x" all count. Unknown models: no vision.
_VISION = re.compile(
    r"(?:^|[/:])(?:"
    r"gemini-"
    r"|gpt-4o|gpt-4\.1|gpt-5"
    r"|claude-(?!2|instant)"
    r"|pixtral|mistral-(?:small|medium)"
    r"|llava|qwen[\d.]*-?vl|gemma-?3"
    r")",
    re.IGNORECASE,
)


def capabilities_of(entry: str, overrides: Mapping[str, Sequence[str]]) -> set[str]:
    """`overrides` (`MODEL_CAPABILITIES`) replaces the table for the entries it names."""
    if entry in overrides:
        return set(overrides[entry])
    return {"vision"} if _VISION.search(entry) else set()


def vision_entries(specification: Sequence[str], overrides: Mapping[str, Sequence[str]]) -> list[str]:
    """The entries that read images, in the order of the specification."""
    return [e for e in specification if "vision" in capabilities_of(e, overrides)]
