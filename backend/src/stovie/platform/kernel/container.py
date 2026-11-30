"""Manual DI container. Ports are registered by their Protocol class in `Module.register`."""

from __future__ import annotations

from typing import Any, TypeVar

from stovie.platform.kernel.capabilities import CapabilityRegistry
from stovie.platform.kernel.events import EventBus
from stovie.platform.kernel.ids import Clock, IdGenerator

T = TypeVar("T")


class Container:
    def __init__(self, *, settings: Any, clock: Clock, ids: IdGenerator) -> None:
        self.settings = settings
        self.clock = clock
        self.ids = ids
        self.bus = EventBus()
        self.capabilities = CapabilityRegistry()
        # FastAPI dependency overrides applied by the app factory, e.g. {require_actor: my_dep}.
        self.dependency_overrides: dict[Any, Any] = {}
        self._items: dict[Any, Any] = {}

    def provide(self, key: type[T], value: T) -> None:
        self._items[key] = value

    def get(self, key: type[T]) -> T:
        try:
            return self._items[key]  # type: ignore[no-any-return]
        except KeyError:
            raise LookupError(f"nothing registered for {key.__name__}") from None
