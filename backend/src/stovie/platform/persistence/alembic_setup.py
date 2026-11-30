"""Alembic wiring. One versions dir for all modules: each revision message starts with the owning
module, e.g. `identity: create users`."""

from __future__ import annotations

from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import Engine

_DIR = Path(__file__).parent / "migrations"


def make_alembic_config(engine: Engine | None = None) -> Config:
    cfg = Config()
    cfg.set_main_option("script_location", str(_DIR))
    cfg.attributes["engine"] = engine
    return cfg


def head_revision() -> str | None:
    return ScriptDirectory.from_config(make_alembic_config()).get_current_head()


def upgrade_to_head(engine: Engine) -> None:
    command.upgrade(make_alembic_config(engine), "head")
