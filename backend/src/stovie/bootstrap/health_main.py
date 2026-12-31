"""Health process entry point (port 8081). Isolated: no fastapi, no platform.http, no modules.

Reads its few settings straight from the environment to stay small and independent of the API's
configuration (a broken API config must not take the health process down).
"""

from __future__ import annotations

import os
from pathlib import Path

from stovie import __version__
from stovie.bootstrap import defaults
from stovie.platform.health.checks import api_check, database_check, storage_check, worker_check
from stovie.platform.health.monitor import HealthMonitor
from stovie.platform.health.server import make_server
from stovie.platform.persistence.alembic_setup import head_revision


def main() -> None:
    data_dir = Path(os.environ.get("APP_DATA_DIR", defaults.DATA_DIR))
    api_port = os.environ.get("APP_PORT", str(defaults.API_PORT))
    # Later modules' light checks are added to this list (Module.health_checks, SPEC 5.6).
    checks = [
        api_check(f"http://127.0.0.1:{api_port}/internal/ping"),
        database_check(data_dir / defaults.DB_FILENAME, head_revision),
        storage_check(data_dir),
        worker_check(data_dir / defaults.DB_FILENAME),
    ]
    monitor = HealthMonitor(checks, version=__version__)
    monitor.start()
    host = os.environ.get("HEALTH_HOST", "127.0.0.1")
    make_server(monitor, host, int(os.environ.get("HEALTH_PORT", defaults.HEALTH_PORT))).serve_forever()


if __name__ == "__main__":
    main()
