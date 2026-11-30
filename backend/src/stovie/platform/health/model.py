"""Health check types. Stdlib only: this package runs in the isolated health process (SPEC 5.6)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any


class CheckFailed(Exception):
    """A check failed. Carries a short code only, never paths, hosts or stack traces."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class HealthCheck:
    """`fn` returns extra detail fields (JSON-safe) or raises CheckFailed(code)."""

    name: str
    fn: Callable[[], dict[str, Any]]
    critical: bool = True
