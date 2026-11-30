import json
import threading
import time
import urllib.error
import urllib.request

from stovie.platform.health.checks import database_check, storage_check
from stovie.platform.health.model import CheckFailed, HealthCheck
from stovie.platform.health.monitor import HealthMonitor
from stovie.platform.health.server import make_server


def ok(**kw):
    return lambda: kw


def test_down_only_after_three_failures_then_recovers():
    state = {"fail": False}

    def fn():
        if state["fail"]:
            raise CheckFailed("unreachable")
        return {"latency_ms": 1}

    m = HealthMonitor([HealthCheck("api", fn)], version="t")
    assert m.snapshot()["status"] == "down"  # unknown until the first check: not ready
    m.run_once()
    assert m.snapshot()["components"]["api"] == {"status": "ok", "latency_ms": 1}
    state["fail"] = True
    for _ in range(2):
        m.run_once()
        assert m.snapshot()["status"] == "ok"
    m.run_once()
    snap = m.snapshot()
    assert snap["status"] == "down" and snap["components"]["api"] == {
        "status": "down",
        "latency_ms": 1,
        "error": "unreachable",
    }
    state["fail"] = False
    m.run_once()
    assert m.snapshot()["status"] == "ok"


def test_non_critical_down_is_degraded_and_errors_are_codes_only():
    def secret_failure():
        raise RuntimeError("/etc/secret/path host.internal")

    m = HealthMonitor(
        [HealthCheck("api", ok()), HealthCheck("x", secret_failure, critical=False)], version="t"
    )
    for _ in range(3):
        m.run_once()
    snap = m.snapshot()
    assert snap["status"] == "degraded" and snap["components"]["x"]["error"] == "error"
    assert "secret" not in json.dumps(snap)


def test_blocked_api_health_still_answers_fast_and_reports_down():
    release = threading.Event()
    starts = []

    def blocked():
        starts.append(1)
        release.wait(5)
        return {}

    m = HealthMonitor([HealthCheck("api", blocked), HealthCheck("storage", ok())], version="t", timeout=0.05)
    server = make_server(m, "127.0.0.1", 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        for _ in range(3):
            m.run_once()
        assert len(starts) == 1  # a hung check is not started again while in flight
        t0 = time.monotonic()
        body = json.loads(urllib.request.urlopen(base + "/health", timeout=2).read())  # noqa: S310
        elapsed = time.monotonic() - t0
        assert elapsed < 0.5
        assert body["components"]["api"] == {"status": "down", "error": "timeout"}
        assert body["components"]["storage"]["status"] == "ok"
        assert body["status"] == "down"
        try:
            urllib.request.urlopen(base + "/health/ready", timeout=2)  # noqa: S310
            raise AssertionError("expected 503")
        except urllib.error.HTTPError as exc:
            assert exc.code == 503
        live = urllib.request.urlopen(base + "/health/live", timeout=2)  # noqa: S310
        assert json.loads(live.read()) == {"status": "ok"}
    finally:
        release.set()
        server.shutdown()


def test_ready_200_when_ok():
    m = HealthMonitor([HealthCheck("api", ok())], version="t")
    m.run_once()
    server = make_server(m, "127.0.0.1", 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        r = urllib.request.urlopen(f"http://127.0.0.1:{server.server_address[1]}/health/ready", timeout=2)
        assert r.status == 200
    finally:
        server.shutdown()


def test_storage_check(tmp_path):
    assert "free_gb" in storage_check(tmp_path, min_free_bytes=1).fn()
    for check, code in [
        (storage_check(tmp_path, min_free_bytes=1 << 62), "low_disk_space"),
        (storage_check(tmp_path / "missing"), "not_writable"),
    ]:
        try:
            check.fn()
        except CheckFailed as exc:
            assert exc.code == code
        else:
            raise AssertionError(code)


def test_database_check(tmp_path):
    import sqlite3

    db = tmp_path / "x.db"
    try:
        database_check(db, lambda: None).fn()
    except CheckFailed as exc:
        assert exc.code == "unreachable"
    conn = sqlite3.connect(db)
    conn.execute("CREATE TABLE alembic_version (version_num TEXT)")
    conn.commit()
    assert database_check(db, lambda: None).fn() == {"migration": "head"}
    try:
        database_check(db, lambda: "abc").fn()
    except CheckFailed as exc:
        assert exc.code == "migration_mismatch"
    conn.execute("INSERT INTO alembic_version VALUES ('abc')")
    conn.commit()
    conn.close()
    assert database_check(db, lambda: "abc").fn() == {"migration": "head"}
