"""Migrations CLI: `stovie-migrate [upgrade]` or `stovie-migrate revision "<module>: message"`.

Importing `bootstrap.modules` loads every module's ORM models, so autogenerate sees all tables.
"""

from __future__ import annotations

import re
import sys

from alembic import command

from stovie.bootstrap import modules as _modules  # noqa: F401  (registers models)
from stovie.bootstrap.settings import Settings
from stovie.platform.persistence.alembic_setup import make_alembic_config, upgrade_to_head
from stovie.platform.persistence.engine import create_sqlite_engine


def main(argv: list[str] | None = None) -> None:
    args = sys.argv[1:] if argv is None else argv
    settings = Settings()  # type: ignore[call-arg]
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    engine = create_sqlite_engine(settings.db_path)
    if args[:1] == ["revision"]:
        message = args[1] if len(args) > 1 else ""
        if not re.match(r"^[a-z_]+: \S", message):
            sys.exit('revision message must start with the owning module: "recipes: add tags"')
        command.revision(make_alembic_config(engine), message=message, autogenerate=True)
    else:
        upgrade_to_head(engine)


if __name__ == "__main__":
    main()
