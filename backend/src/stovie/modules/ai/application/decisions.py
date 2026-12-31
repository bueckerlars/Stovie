"""Port for decision models: they pick one of the given options and say how likely it is (ADR-0025)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Protocol

MAX_OPTIONS = 254  # the providers take 255, one is "none of these"
MIN_PROBABILITY = 0.9  # below, an answer counts as "none of these"


class DecisionFailed(Exception):
    """The provider did not answer. Carries no content."""


@dataclass(frozen=True, slots=True)
class Question:
    text: str
    options: Mapping[str, str]  # key to label

    def __post_init__(self) -> None:
        if not 0 < len(self.options) <= MAX_OPTIONS:
            raise ValueError(f"a question needs 1 to {MAX_OPTIONS} options")


@dataclass(frozen=True, slots=True)
class Answer:
    key: str | None  # one of the question's options, None for none of them
    probability: float


class DecisionModel(Protocol):
    def choose_many(self, use_case: str, background: str, questions: Sequence[Question]) -> list[Answer]:
        """One request, one answer per question. Raises DecisionFailed."""
