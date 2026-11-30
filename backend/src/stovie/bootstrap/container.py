"""Composition root: builds the container and wires platform adapters and modules."""

from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy import Engine
from sqlalchemy.orm import Session, sessionmaker

from stovie.bootstrap.modules import MODULES
from stovie.bootstrap.settings import Settings
from stovie.platform.kernel.container import Container
from stovie.platform.kernel.ids import Clock, IdGenerator, SystemClock, Uuid7Generator
from stovie.platform.kernel.module import Module, ModuleRegistry
from stovie.platform.persistence import create_sqlite_engine
from stovie.platform.storage.blob import BlobStorage, FilesystemBlobStorage


class Wiring:
    """Result of building: the container plus the ordered modules."""

    def __init__(self, container: Container, modules: list[Module], engine: Engine) -> None:
        self.container, self.modules, self.engine = container, modules, engine


def build(settings: Settings, modules: Sequence[Module] | None = None) -> Wiring:
    registry = ModuleRegistry(MODULES if modules is None else modules, settings.modules_disabled)
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    c = Container(settings=settings, clock=SystemClock(), ids=Uuid7Generator())
    engine = create_sqlite_engine(settings.db_path)
    c.provide(Clock, c.clock)
    c.provide(IdGenerator, c.ids)
    c.provide(Engine, engine)
    c.provide(sessionmaker[Session], sessionmaker(engine, expire_on_commit=False))
    c.provide(BlobStorage, FilesystemBlobStorage(settings.media_dir))
    for m in registry.ordered:  # dependencies first
        m.register(c)
        for sub in m.event_handlers():
            c.bus.subscribe(sub.event_type, sub.handler)
        c.capabilities.add(m.capabilities(settings))
    return Wiring(c, registry.ordered, engine)
