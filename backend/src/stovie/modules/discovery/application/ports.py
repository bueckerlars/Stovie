"""Ports of the discovery application layer."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from types import TracebackType
from typing import Protocol, Self
from uuid import UUID


class Status(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"


@dataclass(frozen=True, slots=True)
class MissingItem:
    """One question: what of `options` (catalogue key to name) can replace `missing`?"""

    recipe_id: UUID
    missing: str
    text: str
    options: dict[str, str]


@dataclass(frozen=True, slots=True)
class Substitute:
    recipe_id: UUID
    missing: str
    substitute: str


@dataclass(frozen=True, slots=True)
class SubstituteRequest:
    """One search's open questions. The table of these is the queue, like `import_job` (ADR-0026)."""

    id: UUID
    user_id: UUID
    request_hash: str
    created_at: datetime
    items: list[MissingItem]
    status: Status = Status.QUEUED
    answers: list[Substitute] | None = None


class SubstituteRepository(Protocol):
    def add(self, request: SubstituteRequest) -> None: ...
    def get(self, request_id: UUID) -> SubstituteRequest | None: ...
    def find_since(self, user_id: UUID, request_hash: str, since: datetime) -> UUID | None:
        """The user's newest identical request that did not fail."""

    def count_since(self, user_id: UUID, since: datetime) -> int: ...
    def claim_next(self) -> SubstituteRequest | None:
        """The oldest queued request, now running."""

    def finish(self, request_id: UUID, status: Status, answers: list[Substitute]) -> None: ...
    def requeue_running(self) -> None: ...
    def count_queued(self) -> int: ...
    def delete_before(self, before: datetime) -> None: ...


class DiscoveryUow(Protocol):
    @property
    def requests(self) -> SubstituteRepository: ...

    def commit(self) -> None: ...
    def rollback(self) -> None: ...
    def __enter__(self) -> Self: ...
    def __exit__(
        self, exc_type: type[BaseException] | None, exc: BaseException | None, tb: TracebackType | None
    ) -> None: ...
