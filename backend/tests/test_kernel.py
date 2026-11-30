import time
from dataclasses import dataclass
from uuid import UUID

import pytest
import structlog

from stovie.platform.kernel.errors import ModuleConfigError
from stovie.platform.kernel.events import Event, EventBus
from stovie.platform.kernel.ids import uuid7
from stovie.platform.kernel.module import ModuleRegistry
from stovie.platform.kernel.uow import UnitOfWork


@dataclass
class Mod:
    name: str
    requires: tuple[str, ...] = ()


def names(reg):
    return [m.name for m in reg.ordered]


def test_registry_orders_dependencies_first():
    reg = ModuleRegistry(
        [
            Mod("recipes", ("ingredients", "identity")),
            Mod("identity"),
            Mod("ingredients", ("identity",)),
        ]
    )
    order = names(reg)
    assert order.index("identity") < order.index("ingredients") < order.index("recipes")


def test_registry_missing_dependency():
    with pytest.raises(ModuleConfigError, match="requires 'identity'"):
        ModuleRegistry([Mod("recipes", ("identity",))])


def test_registry_disabled_dependency_is_a_gap():
    with pytest.raises(ModuleConfigError, match="missing or disabled"):
        ModuleRegistry([Mod("identity"), Mod("recipes", ("identity",))], disabled=["identity"])


def test_registry_disabled_leaf_is_dropped_and_unknown_rejected():
    assert names(ModuleRegistry([Mod("identity"), Mod("shopping", ("identity",))], ["shopping"])) == [
        "identity"
    ]
    with pytest.raises(ModuleConfigError, match="unknown"):
        ModuleRegistry([Mod("identity")], disabled=["nope"])


def test_registry_cycle():
    with pytest.raises(ModuleConfigError, match="cycle"):
        ModuleRegistry([Mod("a", ("b",)), Mod("b", ("a",))])


@dataclass(frozen=True, kw_only=True)
class Ping(Event):
    n: int = 0


class FakeUow(UnitOfWork):
    def __init__(self, bus, fail=False):
        super().__init__(bus)
        self.fail, self.log = fail, []

    def _commit(self):
        if self.fail:
            raise RuntimeError("db down")
        self.log.append("commit")

    def _rollback(self):
        self.log.append("rollback")


def test_events_dispatch_only_after_commit():
    bus, seen = EventBus(), []
    uow = FakeUow(bus)
    bus.subscribe(Ping, lambda e: seen.append((e.n, list(uow.log))))
    with uow:
        uow.collect(Ping(n=1))
        assert seen == []
        uow.commit()
    assert seen == [(1, ["commit"])]


def test_events_dropped_on_failed_commit_or_rollback():
    bus, seen = EventBus(), []
    bus.subscribe(Ping, seen.append)
    uow = FakeUow(bus, fail=True)
    with pytest.raises(RuntimeError), uow:
        uow.collect(Ping())
        uow.commit()
    assert seen == [] and uow.log == ["rollback"]


def test_failing_handler_is_logged_and_does_not_raise_or_block_others():
    bus, seen = EventBus(), []

    def boom(_):
        raise ValueError("handler bug")

    bus.subscribe(Ping, boom)
    bus.subscribe(Event, seen.append)  # base class subscription gets subclasses too
    with structlog.testing.capture_logs() as logs:
        bus.dispatch([Ping(n=2)])
    assert len(seen) == 1
    assert [entry["event"] for entry in logs] == ["event_handler_failed"]


def test_uuid7_version_variant_and_timestamp():
    before = int(time.time() * 1000)
    u = uuid7()
    assert isinstance(u, UUID) and u.version == 7 and u.variant == "specified in RFC 4122"
    assert before <= u.int >> 80 <= int(time.time() * 1000) + 1


def test_uuid7_monotonic():
    ids = [uuid7() for _ in range(20_000)]
    assert ids == sorted(ids) and len(set(ids)) == len(ids)
