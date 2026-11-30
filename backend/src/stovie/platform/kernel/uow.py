"""Unit of Work base: collects events, dispatches them only after a successful commit."""

from __future__ import annotations

from types import TracebackType
from typing import Self

from stovie.platform.kernel.events import Event, EventBus


class UnitOfWork:
    """Subclasses implement `_commit` and `_rollback` (see persistence.SqlAlchemyUnitOfWork)."""

    def __init__(self, bus: EventBus) -> None:
        self._bus = bus
        self._events: list[Event] = []

    def collect(self, event: Event) -> None:
        self._events.append(event)

    def commit(self) -> None:
        self._commit()
        events, self._events = self._events, []
        self._bus.dispatch(events)

    def rollback(self) -> None:
        self._events.clear()
        self._rollback()

    def _commit(self) -> None:
        raise NotImplementedError

    def _rollback(self) -> None:
        raise NotImplementedError

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        if exc_type is not None:
            self.rollback()
