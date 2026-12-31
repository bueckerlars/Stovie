"""SQLAlchemy table and repository for substitute requests. The table is the queue."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import JSON, DateTime, Index, String, Uuid, delete, func, select, update
from sqlalchemy.orm import Mapped, Session, mapped_column, sessionmaker

from stovie.modules.discovery.application.ports import MissingItem, Status, Substitute, SubstituteRequest
from stovie.platform.kernel.events import EventBus
from stovie.platform.persistence import Base
from stovie.platform.persistence.engine import SqlAlchemyUnitOfWork


class SubstitutionRow(Base):
    __tablename__ = "discovery_substitution"
    __table_args__ = (
        Index("ix_discovery_substitution_user_id_created_at", "user_id", "created_at"),
        Index("ix_discovery_substitution_status_created_at", "status", "created_at"),
    )
    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    user_id: Mapped[UUID] = mapped_column(Uuid)
    request_hash: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(16))
    questions_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON)
    answers_json: Mapped[list[dict[str, str]] | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime)  # naive UTC


def _naive(at: datetime) -> datetime:
    return at.astimezone(UTC).replace(tzinfo=None)


def _request(r: SubstitutionRow) -> SubstituteRequest:
    return SubstituteRequest(
        id=r.id,
        user_id=r.user_id,
        request_hash=r.request_hash,
        created_at=r.created_at.replace(tzinfo=UTC),
        items=[MissingItem(**{**q, "recipe_id": UUID(q["recipe_id"])}) for q in r.questions_json],
        status=Status(r.status),
        answers=None
        if r.answers_json is None
        else [Substitute(UUID(a["recipe_id"]), a["missing"], a["substitute"]) for a in r.answers_json],
    )


class SqlSubstituteRepository:
    def __init__(self, session: Session) -> None:
        self._s = session

    def add(self, request: SubstituteRequest) -> None:
        self._s.add(
            SubstitutionRow(
                id=request.id,
                user_id=request.user_id,
                request_hash=request.request_hash,
                status=request.status,
                questions_json=[
                    {
                        "recipe_id": str(i.recipe_id),
                        "missing": i.missing,
                        "text": i.text,
                        "options": i.options,
                    }
                    for i in request.items
                ],
                created_at=_naive(request.created_at),
            )
        )
        self._s.flush()

    def get(self, request_id: UUID) -> SubstituteRequest | None:
        row = self._s.get(SubstitutionRow, request_id)
        return _request(row) if row else None

    def find_since(self, user_id: UUID, request_hash: str, since: datetime) -> UUID | None:
        return self._s.scalar(
            select(SubstitutionRow.id)
            .where(
                SubstitutionRow.user_id == user_id,
                SubstitutionRow.request_hash == request_hash,
                SubstitutionRow.status != Status.FAILED,
                SubstitutionRow.created_at > _naive(since),
            )
            .order_by(SubstitutionRow.created_at.desc())
            .limit(1)
        )

    def count_since(self, user_id: UUID, since: datetime) -> int:
        query = select(func.count()).where(
            SubstitutionRow.user_id == user_id, SubstitutionRow.created_at > _naive(since)
        )
        return self._s.scalar(query) or 0

    def claim_next(self) -> SubstituteRequest | None:
        oldest = (
            select(SubstitutionRow.id)
            .where(SubstitutionRow.status == Status.QUEUED)
            .order_by(SubstitutionRow.created_at, SubstitutionRow.id)
            .limit(1)
            .scalar_subquery()
        )
        # One statement: SQLite takes the write lock for it, so no request is claimed twice.
        claimed = self._s.execute(
            update(SubstitutionRow)
            .where(SubstitutionRow.id == oldest, SubstitutionRow.status == Status.QUEUED)
            .values(status=Status.RUNNING)
            .returning(SubstitutionRow.id)
        ).scalar_one_or_none()
        if claimed is None:
            return None
        self._s.expire_all()
        return self.get(claimed)

    def finish(self, request_id: UUID, status: Status, answers: list[Substitute]) -> None:
        self._s.execute(
            update(SubstitutionRow)
            .where(SubstitutionRow.id == request_id)
            .values(
                status=status,
                answers_json=[
                    {"recipe_id": str(a.recipe_id), "missing": a.missing, "substitute": a.substitute}
                    for a in answers
                ],
            )
        )

    def requeue_running(self) -> None:
        self._s.execute(
            update(SubstitutionRow)
            .where(SubstitutionRow.status == Status.RUNNING)
            .values(status=Status.QUEUED)
        )

    def count_queued(self) -> int:
        return self._s.scalar(select(func.count()).where(SubstitutionRow.status == Status.QUEUED)) or 0

    def delete_before(self, before: datetime) -> None:
        self._s.execute(delete(SubstitutionRow).where(SubstitutionRow.created_at < _naive(before)))


class SqlDiscoveryUow(SqlAlchemyUnitOfWork):
    def __init__(self, session_factory: sessionmaker[Session], bus: EventBus) -> None:
        super().__init__(session_factory, bus)
        self.requests = SqlSubstituteRepository(self.session)
