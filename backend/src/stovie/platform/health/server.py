"""Minimal HTTP server for /health/live, /health/ready and /health. Answers only from the cache."""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from stovie.platform.health.monitor import HealthMonitor


def make_server(monitor: HealthMonitor, host: str, port: int) -> ThreadingHTTPServer:
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            path = self.path.split("?", 1)[0].rstrip("/")
            if path == "/health/live":
                self._send(200, {"status": "ok"})
            elif path == "/health/ready":
                snap = monitor.snapshot()
                self._send(503 if snap["status"] == "down" else 200, {"status": snap["status"]})
            elif path == "/health":
                self._send(200, monitor.snapshot())
            else:
                self._send(404, {"error": "not_found"})

        def _send(self, code: int, body: dict[str, object]) -> None:
            data = json.dumps(body).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, format: str, *args: object) -> None:
            pass

    ThreadingHTTPServer.daemon_threads = True
    return ThreadingHTTPServer((host, port), Handler)
