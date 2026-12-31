"""The checks: api, database, storage and (from 0.3.0) worker. Light functions, no framework."""

from __future__ import annotations

import shutil
import sqlite3
import tempfile
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from stovie.platform.health.model import CheckFailed, HealthCheck


def api_check(url: str = "http://127.0.0.1:8000/internal/ping", timeout: float = 2.0) -> HealthCheck:
    def fn() -> dict[str, Any]:
        started = time.monotonic()
        try:
            with urllib.request.urlopen(url, timeout=timeout) as resp:  # noqa: S310  (fixed http URL)
                if resp.status != 200:
                    raise CheckFailed("bad_status")
        except urllib.error.URLError as exc:
            raise CheckFailed("unreachable") from exc
        return {"latency_ms": round((time.monotonic() - started) * 1000)}

    return HealthCheck("api", fn)


def database_check(db_path: Path, expected_head: Callable[[], str | None]) -> HealthCheck:
    """Own read-only connection: SELECT 1 and the Alembic revision equals the expected head."""

    def fn() -> dict[str, Any]:
        try:
            conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=1.0)
        except sqlite3.Error as exc:
            raise CheckFailed("unreachable") from exc
        try:
            conn.execute("SELECT 1").fetchone()
            try:
                row = conn.execute("SELECT version_num FROM alembic_version").fetchone()
            except sqlite3.OperationalError:  # no table yet
                row = None
            current = row[0] if row else None
        except sqlite3.Error as exc:
            raise CheckFailed("query_failed") from exc
        finally:
            conn.close()
        if current != expected_head():
            raise CheckFailed("migration_mismatch")
        return {"migration": "head"}

    return HealthCheck("database", fn)


def storage_check(data_dir: Path, min_free_bytes: int = 1024**3) -> HealthCheck:
    def fn() -> dict[str, Any]:
        try:
            with tempfile.TemporaryFile(dir=data_dir) as f:
                f.write(b"ok")
            free = shutil.disk_usage(data_dir).free
        except OSError as exc:
            raise CheckFailed("not_writable") from exc
        if free < min_free_bytes:
            raise CheckFailed("low_disk_space")
        return {"free_gb": round(free / 1024**3, 1)}

    return HealthCheck("storage", fn)


def worker_check(db_path: Path, max_age_s: float = 60) -> HealthCheck:
    """Not critical: a stopped worker delays imports but the app still serves (`degraded`)."""

    def fn() -> dict[str, Any]:
        try:
            conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=1.0)
        except sqlite3.Error as exc:
            raise CheckFailed("unreachable") from exc
        try:
            row = conn.execute("SELECT beat_at, queued FROM worker_heartbeat WHERE id = 1").fetchone()
        except sqlite3.Error:  # no table yet: not migrated
            row = None
        finally:
            conn.close()
        if row is None:
            raise CheckFailed("no_heartbeat")
        age = (datetime.now(UTC) - datetime.fromisoformat(row[0]).replace(tzinfo=UTC)).total_seconds()
        if age > max_age_s:
            raise CheckFailed("stale_heartbeat")
        return {"heartbeat_age_s": round(age), "queued_jobs": row[1]}

    return HealthCheck("worker", fn, critical=False)
