from alembic import context

from stovie.platform.persistence.base import Base

config = context.config
engine = config.attributes["engine"]  # set by make_alembic_config; modules must be imported by the caller

if context.is_offline_mode():
    raise RuntimeError("offline migrations are not supported")


def include_object(obj, name, type_, reflected, compare_to):  # type: ignore[no-untyped-def]
    """The FTS5 virtual table and its shadow tables are created by hand in the recipes migration."""
    return not (type_ == "table" and name is not None and name.startswith("recipe_fts"))


with engine.connect() as connection:
    context.configure(
        connection=connection,
        target_metadata=Base.metadata,
        render_as_batch=True,
        include_object=include_object,
    )
    with context.begin_transaction():
        context.run_migrations()
