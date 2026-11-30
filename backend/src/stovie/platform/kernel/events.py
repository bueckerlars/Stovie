"""In-process event bus. Events are dispatched after commit; handlers never break the caller."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

import structlog

from stovie.platform.kernel.ids import uuid7

log = structlog.get_logger()


@dataclass(frozen=True, kw_only=True)
class Event:
    """Base for domain events: immutable facts carrying IDs, never domain objects."""

    event_id: UUID = field(default_factory=uuid7)
    occurred_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    schema_version: int = 1


@dataclass(frozen=True)
class Subscription:
    event_type: type[Event]
    handler: Callable[[Any], None]  # sync, see platform.persistence docstring


class EventBus:
    def __init__(self) -> None:
        self._subs: list[Subscription] = []

    def subscribe(self, event_type: type[Event], handler: Callable[[Any], None]) -> None:
        self._subs.append(Subscription(event_type, handler))

    def dispatch(self, events: list[Event]) -> None:
        for event in events:
            for sub in self._subs:
                if isinstance(event, sub.event_type):
                    try:
                        sub.handler(event)
                    except Exception:
                        log.exception("event_handler_failed", event_type=type(event).__name__)
