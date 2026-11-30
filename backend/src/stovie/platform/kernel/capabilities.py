"""Capability registry: feature flags reported by `GET /api/v1/system/capabilities`."""

from __future__ import annotations

from collections.abc import Callable


class CapabilityRegistry:
    def __init__(self) -> None:
        self._caps: dict[str, bool] = {}
        self._providers: list[Callable[[], dict[str, bool]]] = []

    def add(self, caps: dict[str, bool]) -> None:
        self._caps.update(caps)

    def add_provider(self, provider: Callable[[], dict[str, bool]]) -> None:
        """For flags that depend on runtime state (e.g. a setting). Evaluated on every snapshot."""
        self._providers.append(provider)

    def snapshot(self) -> dict[str, bool]:
        caps = dict(self._caps)
        for provider in self._providers:
            caps.update(provider())
        return dict(sorted(caps.items()))
