"""SQLAlchemy table and repository for private ingredient aliases."""

from __future__ import annotations

from collections.abc import Mapping
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import DateTime, String, Uuid, select
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.orm import Mapped, Session, mapped_column, sessionmaker

from stovie.modules.ingredients.application.ports import Alias, Source
from stovie.platform.kernel.events import EventBus
from stovie.platform.persistence import Base
from stovie.platform.persistence.engine import SqlAlchemyUnitOfWork


class IngredientAliasRow(Base):
    __tablename__ = "ingredient_alias"
    user_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    name: Mapped[str] = mapped_column(String(400), primary_key=True)  # normalised
    ingredient_id: Mapped[UUID | None] = mapped_column(Uuid, nullable=True)  # an id of the catalogue file
    source: Mapped[str] = mapped_column(String(16))
    created_at: Mapped[datetime] = mapped_column(DateTime)  # naive UTC


def _values(user_id: UUID, name: str, alias: Alias, at: datetime) -> dict[str, object]:
    return {
        "user_id": user_id,
        "name": name,
        "ingredient_id": alias.ingredient_id,
        "source": alias.source.value,
        "created_at": at.astimezone(UTC).replace(tzinfo=None),
    }


class SqlAliasRepository:
    def __init__(self, session: Session) -> None:
        self._s = session

    def for_user(self, user_id: UUID) -> dict[str, Alias]:
        rows = self._s.scalars(select(IngredientAliasRow).where(IngredientAliasRow.user_id == user_id))
        return {r.name: Alias(r.ingredient_id, Source(r.source)) for r in rows}

    def add_missing(self, user_id: UUID, aliases: Mapping[str, Alias], at: datetime) -> None:
        for name, alias in aliases.items():
            self._s.execute(
                insert(IngredientAliasRow).values(_values(user_id, name, alias, at)).on_conflict_do_nothing()
            )

    def put(self, user_id: UUID, name: str, alias: Alias, at: datetime) -> None:
        values = _values(user_id, name, alias, at)
        self._s.execute(
            insert(IngredientAliasRow)
            .values(values)
            .on_conflict_do_update(index_elements=["user_id", "name"], set_=values)
        )


class SqlIngredientsUow(SqlAlchemyUnitOfWork):
    def __init__(self, session_factory: sessionmaker[Session], bus: EventBus) -> None:
        super().__init__(session_factory, bus)
        self.aliases = SqlAliasRepository(self.session)
