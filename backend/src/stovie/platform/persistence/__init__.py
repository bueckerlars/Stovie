"""SQLite persistence. Sync SQLAlchemy: routers are plain `def`, so FastAPI runs them (and the
sessions they open) in its threadpool and the event loop is never blocked by the database."""

from stovie.platform.persistence import heartbeat as _heartbeat  # noqa: F401  (registers the table)
from stovie.platform.persistence.base import Base
from stovie.platform.persistence.engine import SqlAlchemyUnitOfWork, create_sqlite_engine

__all__ = ["Base", "SqlAlchemyUnitOfWork", "create_sqlite_engine"]
