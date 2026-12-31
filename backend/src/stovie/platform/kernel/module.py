"""Module protocol and registry (SPEC 5.2)."""

from __future__ import annotations

from collections.abc import Callable, Collection, Sequence
from dataclasses import dataclass
from graphlib import CycleError, TopologicalSorter
from typing import Any, Protocol

from fastapi import APIRouter

from stovie.platform.health.model import HealthCheck
from stovie.platform.kernel.container import Container
from stovie.platform.kernel.errors import ModuleConfigError
from stovie.platform.kernel.events import Subscription


@dataclass(frozen=True)
class JobRunner:
    """A module's background work, run one job at a time by the worker process (SPEC 5.6)."""

    name: str
    run_next: Callable[[], bool]  # runs one job; False when there was none
    recover: Callable[[], None] = lambda: None  # at worker start and after an error: jobs left running
    queued: Callable[[], int] = lambda: 0  # waiting jobs, for the heartbeat


class Module(Protocol):
    name: str
    requires: tuple[str, ...]

    def register(self, container: Container) -> None: ...
    def routers(self) -> list[APIRouter]: ...  # own paths, mounted under /api/v1
    def event_handlers(self) -> list[Subscription]: ...
    def health_checks(self) -> list[HealthCheck]: ...
    def jobs(self) -> list[JobRunner]: ...  # run by the worker, not the API
    def capabilities(self, settings: Any) -> dict[str, bool]: ...


class ModuleRegistry:
    """Validates `requires` and exposes modules in dependency order (dependencies first)."""

    def __init__(self, modules: Sequence[Module], disabled: Collection[str] = ()) -> None:
        names = [m.name for m in modules]
        if len(set(names)) != len(names):
            raise ModuleConfigError("duplicate module names")
        unknown = set(disabled) - set(names)
        if unknown:
            raise ModuleConfigError(f"STOVIE_MODULES__DISABLED names unknown modules: {sorted(unknown)}")
        active = {m.name: m for m in modules if m.name not in disabled}
        for m in active.values():
            for dep in m.requires:
                if dep not in active:
                    raise ModuleConfigError(
                        f"module '{m.name}' requires '{dep}', which is missing or disabled"
                    )
        try:
            order = TopologicalSorter({n: m.requires for n, m in active.items()}).static_order()
            self.ordered: list[Module] = [active[n] for n in order]
        except CycleError as exc:
            raise ModuleConfigError(f"module dependency cycle: {exc.args[1]}") from exc
