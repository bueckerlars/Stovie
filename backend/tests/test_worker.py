import threading
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy.orm import sessionmaker

from stovie.bootstrap.worker_main import _migrated, run
from stovie.modules.importing.adapters.outbound.persistence import SqlImportingUow
from stovie.modules.importing.application.jobs import ImportJobs
from stovie.modules.importing.domain.job import ImportJob, JobStatus, SourceType
from stovie.platform.health.checks import worker_check
from stovie.platform.health.model import CheckFailed
from stovie.platform.kernel.events import EventBus
from stovie.platform.kernel.ids import SystemClock, Uuid7Generator, uuid7
from stovie.platform.kernel.module import JobRunner
from stovie.platform.persistence import create_sqlite_engine
from stovie.platform.persistence.alembic_setup import upgrade_to_head
from stovie.platform.persistence.heartbeat import beat

NOW = datetime.now(UTC)


@pytest.fixture
def db(tmp_path):
    engine = create_sqlite_engine(tmp_path / "stovie.db")
    assert not _migrated(engine)
    upgrade_to_head(engine)
    assert _migrated(engine)
    return engine, tmp_path / "stovie.db"


def add(engine, n=1, status=JobStatus.QUEUED, **kw):
    sessions = sessionmaker(engine, expire_on_commit=False)
    jobs = [ImportJob(uuid7(), SourceType.TEXT, status, uuid4(), NOW, NOW, **kw) for _ in range(n)]
    with SqlImportingUow(sessions, EventBus()) as u:
        for j in jobs:
            u.jobs.add(j)
        u.commit()
    return jobs


def test_claims_are_exclusive_across_sessions(db):
    engine, _ = db
    add(engine, 20)
    claimed: list = []

    def claim():
        sessions = sessionmaker(engine, expire_on_commit=False)
        while True:
            with SqlImportingUow(sessions, EventBus()) as u:
                job = u.jobs.claim_next(NOW)
                u.commit()
            if job is None:
                return
            claimed.append(job.id)

    threads = [threading.Thread(target=claim) for _ in range(3)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(claimed) == 20 and len(set(claimed)) == 20


def test_restart_puts_running_jobs_back_or_fails_them(db):
    engine, _ = db
    once, twice = (add(engine, status=JobStatus.EXTRACTING, attempts=n)[0] for n in (1, 2))
    sessions = sessionmaker(engine, expire_on_commit=False)
    uow = lambda: SqlImportingUow(sessions, EventBus())  # noqa: E731
    jobs = ImportJobs(uow, blobs=None, imports=None, pdf=None, clock=SystemClock(), ids=Uuid7Generator())
    jobs.recover()
    with SqlImportingUow(sessions, EventBus()) as u:
        assert u.jobs.get(once.id).status is JobStatus.QUEUED
        crashed = u.jobs.get(twice.id)
    assert crashed.status is JobStatus.FAILED and crashed.error.code == "import_crashed"
    assert jobs.queued() == 1


def test_heartbeat_and_health_check(db):
    engine, path = db
    check = worker_check(path)
    with pytest.raises(CheckFailed, match="no_heartbeat"):
        check.fn()
    assert not check.critical
    beat(engine, 3, datetime.now(UTC))
    beat(engine, 2, datetime.now(UTC))  # one row, updated
    assert check.fn() == {"heartbeat_age_s": 0, "queued_jobs": 2}
    beat(engine, 0, NOW - timedelta(seconds=61))
    with pytest.raises(CheckFailed, match="stale_heartbeat"):
        check.fn()


def test_health_check_before_migration(tmp_path):
    create_sqlite_engine(tmp_path / "stovie.db").connect().close()
    with pytest.raises(CheckFailed, match="no_heartbeat"):
        worker_check(tmp_path / "stovie.db").fn()


def test_run_recovers_first_and_finishes_the_current_job_on_stop():
    stop, log = threading.Event(), []
    jobs = iter([True, True, False])

    def run_next():
        log.append("job")
        done = next(jobs)
        if not done:
            stop.set()  # SIGTERM during an idle round
        return done

    def failing():
        raise RuntimeError("one bad job does not stop the worker")

    runners = [
        JobRunner("a", run_next, recover=lambda: log.append("recover")),
        JobRunner("b", failing),
    ]
    run(runners, stop)
    assert log == ["recover", "job", "job", "job"]


def test_a_failed_pass_recovers_before_the_next_one():
    stop, calls = threading.Event(), []

    def run_next():
        calls.append("run")
        if len(calls) == 2:
            raise RuntimeError("database is locked")
        stop.set()
        return False

    run([JobRunner("x", run_next, recover=lambda: calls.append("recover"))], stop)
    assert calls == ["recover", "run", "recover", "run"]
