"""Background check loop with cached answers (SPEC 5.6). Stdlib only, thread based.

A hung check never blocks the loop or the HTTP answers: each check runs in its own daemon thread,
the loop waits at most `timeout`, and a still-running check is not started a second time.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from stovie.platform.health.model import CheckFailed, HealthCheck

FAILURES_UNTIL_DOWN = 3


@dataclass
class _State:
    check: HealthCheck
    status: str = "unknown"  # unknown | ok | down
    failures: int = 0
    detail: dict[str, Any] | None = None
    error: str | None = None
    running: threading.Thread | None = None
    box: dict[str, Any] | None = None


class HealthMonitor:
    def __init__(
        self,
        checks: Sequence[HealthCheck],
        *,
        version: str,
        interval: float = 5.0,
        timeout: float = 2.0,
    ) -> None:
        self._states = [_State(c) for c in checks]
        self._version = version
        self._interval = interval
        self._timeout = timeout
        self._lock = threading.Lock()
        self._started = time.monotonic()
        self._checked_at: str | None = None
        self._stop = threading.Event()

    def start(self) -> None:
        threading.Thread(target=self._loop, name="health-loop", daemon=True).start()

    def stop(self) -> None:
        self._stop.set()

    def _loop(self) -> None:
        while not self._stop.is_set():
            self.run_once()
            self._stop.wait(self._interval)

    def run_once(self) -> None:
        deadline = time.monotonic() + self._timeout
        for s in self._states:
            if s.running is None:
                s.box = {}
                s.running = threading.Thread(
                    target=self._run,
                    args=(s.check, s.box),
                    daemon=True,
                    name=f"health-{s.check.name}",
                )
                s.running.start()
        for s in self._states:
            if s.running is None:
                continue
            s.running.join(max(0.0, deadline - time.monotonic()))
            if s.running.is_alive():
                self._record(s, None, "timeout")  # keep the thread as in-flight, do not start another
                continue
            box, s.running = s.box or {}, None
            self._record(s, box.get("detail"), box.get("error"))
        with self._lock:
            self._checked_at = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")

    @staticmethod
    def _run(check: HealthCheck, box: dict[str, Any]) -> None:
        try:
            box["detail"] = check.fn()
        except CheckFailed as exc:
            box["error"] = exc.code
        except Exception:
            box["error"] = "error"

    def _record(self, s: _State, detail: dict[str, Any] | None, error: str | None) -> None:
        with self._lock:
            s.error = error
            if error is None:
                s.status, s.failures, s.detail = "ok", 0, detail or {}
            else:
                s.failures += 1
                if s.failures >= FAILURES_UNTIL_DOWN:
                    s.status = "down"

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            components: dict[str, Any] = {}
            overall = "ok"
            for s in self._states:
                body: dict[str, Any] = {"status": s.status, **(s.detail or {})}
                if s.error:
                    body["error"] = s.error
                components[s.check.name] = body
                if s.status != "ok":
                    if s.check.critical:
                        overall = "down"
                    elif overall == "ok":
                        overall = "degraded"
            return {
                "status": overall,
                "version": self._version,
                "checked_at": self._checked_at,
                "uptime_s": round(time.monotonic() - self._started),
                "components": components,
            }
