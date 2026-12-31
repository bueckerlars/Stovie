"""Public facade of the ai module."""

from __future__ import annotations

from collections.abc import Callable

from stovie.modules.ai.application.decisions import (
    MIN_PROBABILITY,
    Answer,
    DecisionFailed,
    DecisionModel,
    Question,
)

__all__ = [
    "MIN_PROBABILITY",
    "Answer",
    "DecisionFailed",
    "DecisionModel",
    "Question",
    "decision_model",
    "has_decision_model",
]

# Set by AiModule.register (one app per process; the last registration wins).
_decision_model: Callable[[], DecisionModel] | None = None


def has_decision_model() -> bool:
    """Whether the worker can answer questions. Loads nothing."""
    return _decision_model is not None


def decision_model() -> DecisionModel | None:
    """None without DECISION_MODEL_SPECIFICATION. For the worker only: the first call loads the SDKs."""
    return _decision_model() if _decision_model else None
