"""The worker's heartbeat: one row, written every 10 s, read by the health check (SPEC 5.6)."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import Column, DateTime, Engine, Integer, Table, insert, update

from stovie.platform.persistence.base import Base

worker_heartbeat = Table(
    "worker_heartbeat",
    Base.metadata,
    Column("id", Integer, primary_key=True),
    Column("beat_at", DateTime, nullable=False),  # naive UTC
    Column("queued", Integer, nullable=False),
)


def beat(engine: Engine, queued: int, now: datetime) -> None:
    values = {"beat_at": now.astimezone(UTC).replace(tzinfo=None), "queued": queued}
    with engine.begin() as conn:
        updated = conn.execute(update(worker_heartbeat).where(worker_heartbeat.c.id == 1).values(values))
        if not updated.rowcount:
            conn.execute(insert(worker_heartbeat).values(id=1, **values))
