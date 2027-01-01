"""SQLAlchemy tables and repository for import jobs and their sources. The job table is the queue."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    TypeDecorator,
    Uuid,
    delete,
    func,
    select,
    update,
)
from sqlalchemy.orm import Mapped, Session, mapped_column, sessionmaker

from stovie.modules.importing.domain.job import (
    OPEN,
    AssetKind,
    ImportJob,
    JobError,
    JobStatus,
    SourceAsset,
    SourceType,
)
from stovie.platform.kernel.events import EventBus
from stovie.platform.persistence import Base
from stovie.platform.persistence.engine import SqlAlchemyUnitOfWork


class UtcDateTime(TypeDecorator[datetime]):
    """SQLite has no time zones: store naive UTC, return aware UTC."""

    impl = DateTime
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect: Any) -> datetime | None:
        return None if value is None else value.astimezone(UTC).replace(tzinfo=None)

    def process_result_value(self, value: datetime | None, dialect: Any) -> datetime | None:
        return None if value is None else value.replace(tzinfo=UTC)


class ImportJobRow(Base):
    __tablename__ = "import_job"
    __table_args__ = (
        Index("ix_import_job_status_created_at", "status", "created_at"),
        Index("ix_import_job_created_by_created_at", "created_by", "created_at"),
    )
    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    source_type: Mapped[str] = mapped_column(String(16))
    status: Mapped[str] = mapped_column(String(16))
    error: Mapped[dict[str, str] | None] = mapped_column(JSON, nullable=True)  # {"code", "detail"}
    draft_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    recipe_id: Mapped[UUID | None] = mapped_column(Uuid, nullable=True)
    created_by: Mapped[UUID] = mapped_column(Uuid)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime)
    updated_at: Mapped[datetime] = mapped_column(UtcDateTime)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    used_ai: Mapped[bool] = mapped_column(Boolean, default=False)
    replaces: Mapped[UUID | None] = mapped_column(Uuid, nullable=True)


class AiUseRow(Base):
    """One per use of a model. Apart from the jobs, so that discarding a job does not free the limit."""

    __tablename__ = "import_ai_use"
    __table_args__ = (Index("ix_import_ai_use_user_id_used_at", "user_id", "used_at"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[UUID] = mapped_column(Uuid)
    used_at: Mapped[datetime] = mapped_column(UtcDateTime)


class AiLimitRow(Base):
    """Monthly uses of a model; NULL is unlimited. The all-zero id holds the default."""

    __tablename__ = "import_ai_limit"
    user_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    monthly_limit: Mapped[int | None] = mapped_column(Integer, nullable=True)


class SourceAssetRow(Base):
    __tablename__ = "source_asset"
    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    import_job_id: Mapped[UUID] = mapped_column(ForeignKey("import_job.id", ondelete="CASCADE"), index=True)
    recipe_id: Mapped[UUID | None] = mapped_column(Uuid, nullable=True, index=True)  # recipes' id only
    kind: Mapped[str] = mapped_column(String(16))
    url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    blob_path: Mapped[str | None] = mapped_column(String(64), nullable=True)
    mime: Mapped[str | None] = mapped_column(String(64), nullable=True)
    page_no: Mapped[int | None] = mapped_column(Integer, nullable=True)


def _job(r: ImportJobRow) -> ImportJob:
    return ImportJob(
        id=r.id,
        source_type=SourceType(r.source_type),
        status=JobStatus(r.status),
        created_by=r.created_by,
        created_at=r.created_at,
        updated_at=r.updated_at,
        error=JobError(**r.error) if r.error else None,
        draft_json=r.draft_json,
        recipe_id=r.recipe_id,
        attempts=r.attempts,
        used_ai=r.used_ai,
        replaces=r.replaces,
    )


def _asset(r: SourceAssetRow) -> SourceAsset:
    return SourceAsset(
        r.id, r.import_job_id, AssetKind(r.kind), r.mime, r.url, r.blob_path, r.page_no, r.recipe_id
    )


def _fill(row: ImportJobRow, j: ImportJob) -> None:
    row.status, row.updated_at, row.recipe_id = j.status, j.updated_at, j.recipe_id
    row.error = {"code": j.error.code, "detail": j.error.detail} if j.error else None
    row.draft_json, row.attempts, row.used_ai = j.draft_json, j.attempts, j.used_ai


class SqlImportJobRepository:
    def __init__(self, session: Session) -> None:
        self._s = session

    def add(self, job: ImportJob) -> None:
        row = ImportJobRow(
            id=job.id,
            source_type=job.source_type,
            created_by=job.created_by,
            created_at=job.created_at,
            replaces=job.replaces,
        )
        _fill(row, job)
        self._s.add(row)
        self._s.flush()

    def get(self, job_id: UUID) -> ImportJob | None:
        row = self._s.get(ImportJobRow, job_id)
        return _job(row) if row else None

    def update(self, job: ImportJob) -> None:
        row = self._s.get(ImportJobRow, job.id)
        if row is not None:  # discarded meanwhile
            _fill(row, job)
            self._s.flush()

    def delete(self, job_id: UUID) -> None:
        self._s.execute(delete(ImportJobRow).where(ImportJobRow.id == job_id))

    def claim_next(self, now: datetime) -> ImportJob | None:
        oldest = (
            select(ImportJobRow.id)
            .where(ImportJobRow.status == JobStatus.QUEUED)
            .order_by(ImportJobRow.created_at, ImportJobRow.id)
            .limit(1)
            .scalar_subquery()
        )
        # One statement: SQLite takes the write lock for it, so two workers never claim the same row.
        claimed = self._s.execute(
            update(ImportJobRow)
            .where(ImportJobRow.id == oldest, ImportJobRow.status == JobStatus.QUEUED)
            .values(
                status=JobStatus.EXTRACTING,
                attempts=ImportJobRow.attempts + 1,
                updated_at=now,
            )
            .returning(ImportJobRow.id)
        ).scalar_one_or_none()
        if claimed is None:
            return None
        self._s.expire_all()
        return self.get(claimed)

    def move(self, job_id: UUID, old: JobStatus, new: JobStatus, now: datetime) -> bool:
        moved = self._s.execute(
            update(ImportJobRow)
            .where(ImportJobRow.id == job_id, ImportJobRow.status == old)
            .values(status=new, updated_at=now)
            .returning(ImportJobRow.id)
        ).scalar_one_or_none()
        return moved is not None

    def running(self) -> list[ImportJob]:
        rows = self._s.scalars(select(ImportJobRow).where(ImportJobRow.status == JobStatus.EXTRACTING))
        return [_job(r) for r in rows]

    def count_queued(self) -> int:
        query = select(func.count()).select_from(ImportJobRow).where(ImportJobRow.status == JobStatus.QUEUED)
        return self._s.scalar(query) or 0

    def open_jobs(self, user_id: UUID) -> list[ImportJob]:
        rows = self._s.scalars(
            select(ImportJobRow)
            .where(ImportJobRow.created_by == user_id, ImportJobRow.status.in_(OPEN))
            .order_by(ImportJobRow.created_at.desc(), ImportJobRow.id.desc())
        )
        return [_job(r) for r in rows]

    def count_ai_since(self, user_id: UUID, since: datetime) -> int:
        query = select(func.count()).where(AiUseRow.user_id == user_id, AiUseRow.used_at > since)
        return self._s.scalar(query) or 0

    def ai_uses_since(self, since: datetime) -> dict[UUID, int]:
        query = select(AiUseRow.user_id, func.count()).where(AiUseRow.used_at >= since)
        rows = self._s.execute(query.group_by(AiUseRow.user_id))
        return {row[0]: row[1] for row in rows}

    def ai_limits(self) -> dict[UUID, int | None]:
        return {r.user_id: r.monthly_limit for r in self._s.scalars(select(AiLimitRow))}

    def set_ai_limit(self, user_id: UUID, limit: int | None) -> None:
        self._s.merge(AiLimitRow(user_id=user_id, monthly_limit=limit))
        self._s.flush()

    def delete_ai_limit(self, user_id: UUID) -> None:
        self._s.execute(delete(AiLimitRow).where(AiLimitRow.user_id == user_id))

    def forget_ai_uses(self, before: datetime) -> None:
        self._s.execute(delete(AiUseRow).where(AiUseRow.used_at < before))

    def record_ai_use(self, user_id: UUID, now: datetime) -> None:
        self._s.add(AiUseRow(user_id=user_id, used_at=now))
        self._s.flush()

    def add_asset(self, asset: SourceAsset) -> None:
        self._s.add(
            SourceAssetRow(
                id=asset.id,
                import_job_id=asset.import_job_id,
                recipe_id=asset.recipe_id,
                kind=asset.kind,
                url=asset.url,
                blob_path=asset.blob_path,
                mime=asset.mime,
                page_no=asset.page_no,
            )
        )
        self._s.flush()

    def assets(self, job_id: UUID) -> list[SourceAsset]:
        rows = self._s.scalars(
            select(SourceAssetRow)
            .where(SourceAssetRow.import_job_id == job_id)
            .order_by(SourceAssetRow.page_no, SourceAssetRow.id)
        )
        return [_asset(r) for r in rows]

    def get_asset(self, asset_id: UUID) -> SourceAsset | None:
        row = self._s.get(SourceAssetRow, asset_id)
        return _asset(row) if row else None

    def recipe_assets(self, recipe_id: UUID) -> list[SourceAsset]:
        rows = self._s.scalars(
            select(SourceAssetRow)
            .where(SourceAssetRow.recipe_id == recipe_id)
            .order_by(SourceAssetRow.import_job_id, SourceAssetRow.page_no, SourceAssetRow.id)
        )
        return [_asset(r) for r in rows]

    def link_assets(self, job_id: UUID, recipe_id: UUID) -> None:
        self._s.execute(
            update(SourceAssetRow).where(SourceAssetRow.import_job_id == job_id).values(recipe_id=recipe_id)
        )


class SqlImportingUow(SqlAlchemyUnitOfWork):
    def __init__(self, session_factory: sessionmaker[Session], bus: EventBus) -> None:
        super().__init__(session_factory, bus)
        self.jobs = SqlImportJobRepository(self.session)
