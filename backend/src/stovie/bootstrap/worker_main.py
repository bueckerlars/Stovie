"""Worker process entry point: runs the modules' jobs one at a time (SPEC 5.6). No port.

Only this process calls models, so only it loads pydantic_ai and the provider SDKs.
"""

from __future__ import annotations

import os
import signal
import threading
from collections.abc import Sequence

import structlog
from alembic.runtime.migration import MigrationContext
from pydantic import ValidationError
from sqlalchemy import Engine

from stovie.bootstrap.container import build
from stovie.bootstrap.logging_setup import configure_logging
from stovie.bootstrap.settings import Settings
from stovie.bootstrap.telemetry import configure_telemetry
from stovie.platform.kernel.errors import ModuleConfigError
from stovie.platform.kernel.ids import Clock
from stovie.platform.kernel.module import JobRunner
from stovie.platform.persistence.alembic_setup import head_revision
from stovie.platform.persistence.heartbeat import beat

log = structlog.get_logger()

IDLE_S = 1.0
HEARTBEAT_S = 10.0


def _migrated(engine: Engine) -> bool:
    """The API migrates on start; the worker waits for it instead of migrating concurrently."""
    with engine.connect() as conn:
        return MigrationContext.configure(conn).get_current_revision() == head_revision()


def _heartbeat(engine: Engine, runners: Sequence[JobRunner], clock: Clock, stop: threading.Event) -> None:
    # Own thread: a long model call must not make the worker look dead.
    while not stop.is_set():
        try:
            beat(engine, sum(r.queued() for r in runners), clock.now())
        except Exception as e:
            log.warning("worker_heartbeat_failed", error=type(e).__name__)
        stop.wait(HEARTBEAT_S)


def run(runners: Sequence[JobRunner], stop: threading.Event) -> None:
    """Runs jobs until `stop` is set; the current job is always finished first."""
    for r in runners:
        r.recover()
    broken: set[str] = set()  # a failed pass, e.g. "database is locked", may have left its job running
    while not stop.is_set():
        worked = False
        for r in runners:
            if stop.is_set():
                break
            try:
                if r.name in broken:
                    r.recover()
                    broken.discard(r.name)
                worked = r.run_next() or worked
            except Exception:
                log.exception("worker_job_failed", runner=r.name)
                broken.add(r.name)
        if not worked:
            stop.wait(IDLE_S)


def main() -> None:
    try:
        settings = Settings()  # type: ignore[call-arg]
    except ValidationError as exc:  # never print input values (the secret)
        fields = ", ".join(str(e["loc"][0]) + ": " + e["msg"] for e in exc.errors())
        raise SystemExit(f"Invalid configuration: {fields}") from None
    configure_logging(dev=settings.app_env == "dev")
    os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")  # pydantic_ai prints a banner to stdout otherwise
    uses_models = settings.ai.model_specification or settings.ai.decision_model_specification
    if uses_models and settings.ai.logfire_token:
        configure_telemetry(settings.ai.logfire_token)
    try:
        wiring = build(settings)
    except ModuleConfigError as exc:
        raise SystemExit(f"Invalid configuration: {exc}") from None
    stop = threading.Event()
    for sig in (signal.SIGTERM, signal.SIGINT):
        signal.signal(sig, lambda *_: stop.set())
    while not _migrated(wiring.engine):
        log.info("worker_waiting_for_migrations")
        if stop.wait(2):
            return
    runners = [r for m in wiring.modules for r in m.jobs()]
    clock = wiring.container.clock
    threading.Thread(
        target=_heartbeat, args=(wiring.engine, runners, clock, stop), name="heartbeat", daemon=True
    ).start()
    log.info("worker_started", runners=[r.name for r in runners])
    run(runners, stop)
    log.info("worker_stopped")


if __name__ == "__main__":
    main()
