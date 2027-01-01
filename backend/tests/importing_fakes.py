"""In-memory fakes for the importing job ports (application-layer tests)."""

from __future__ import annotations

from collections import Counter
from dataclasses import replace
from datetime import datetime
from uuid import UUID

from stovie.modules.importing.domain.job import OPEN, ImportJob, JobStatus, SourceAsset


class FakeJobRepo:
    def __init__(self) -> None:
        self.jobs: dict[UUID, ImportJob] = {}
        self.assets_: dict[UUID, SourceAsset] = {}
        self.ai_uses: list[tuple[UUID, datetime]] = []
        self.ai_limits_: dict[UUID, int | None] = {}

    def add(self, job: ImportJob) -> None:
        self.jobs[job.id] = replace(job)

    def get(self, job_id: UUID) -> ImportJob | None:
        j = self.jobs.get(job_id)
        return replace(j) if j else None

    def update(self, job: ImportJob) -> None:
        if job.id in self.jobs:
            self.jobs[job.id] = replace(job)

    def delete(self, job_id: UUID) -> None:
        self.jobs.pop(job_id, None)
        self.assets_ = {k: a for k, a in self.assets_.items() if a.import_job_id != job_id}

    def claim_next(self, now: datetime) -> ImportJob | None:
        queued = sorted(
            (j for j in self.jobs.values() if j.status is JobStatus.QUEUED),
            key=lambda j: (j.created_at, j.id),
        )
        if not queued:
            return None
        queued[0].start(now)
        return replace(queued[0])

    def move(self, job_id: UUID, old: JobStatus, new: JobStatus, now: datetime) -> bool:
        job = self.jobs.get(job_id)
        if job is None or job.status is not old:
            return False
        job.status, job.updated_at = new, now
        return True

    def running(self) -> list[ImportJob]:
        return [replace(j) for j in self.jobs.values() if j.status is JobStatus.EXTRACTING]

    def count_queued(self) -> int:
        return sum(1 for j in self.jobs.values() if j.status is JobStatus.QUEUED)

    def open_jobs(self, user_id: UUID) -> list[ImportJob]:
        mine = [replace(j) for j in self.jobs.values() if j.created_by == user_id and j.status in OPEN]
        return sorted(mine, key=lambda j: (j.created_at, j.id), reverse=True)

    def count_ai_since(self, user_id: UUID, since: datetime) -> int:
        return sum(1 for user, at in self.ai_uses if user == user_id and at > since)

    def ai_uses_since(self, since: datetime) -> dict[UUID, int]:
        return dict(Counter(user for user, at in self.ai_uses if at >= since))

    def ai_limits(self) -> dict[UUID, int | None]:
        return dict(self.ai_limits_)

    def set_ai_limit(self, user_id: UUID, limit: int | None) -> None:
        self.ai_limits_[user_id] = limit

    def delete_ai_limit(self, user_id: UUID) -> None:
        self.ai_limits_.pop(user_id, None)

    def forget_ai_uses(self, before: datetime) -> None:
        self.ai_uses = [(u, at) for u, at in self.ai_uses if at >= before]

    def record_ai_use(self, user_id: UUID, now: datetime) -> None:
        self.ai_uses.append((user_id, now))

    def add_asset(self, asset: SourceAsset) -> None:
        self.assets_[asset.id] = asset

    def assets(self, job_id: UUID) -> list[SourceAsset]:
        mine = [a for a in self.assets_.values() if a.import_job_id == job_id]
        return sorted(mine, key=lambda a: (a.page_no or 0, a.id))

    def get_asset(self, asset_id: UUID) -> SourceAsset | None:
        return self.assets_.get(asset_id)

    def recipe_assets(self, recipe_id: UUID) -> list[SourceAsset]:
        mine = [a for a in self.assets_.values() if a.recipe_id == recipe_id]
        return sorted(mine, key=lambda a: (a.import_job_id, a.page_no or 0, a.id))

    def link_assets(self, job_id: UUID, recipe_id: UUID) -> None:
        for k, a in self.assets_.items():
            if a.import_job_id == job_id:
                self.assets_[k] = replace(a, recipe_id=recipe_id)


class FakeImportingUow:
    def __init__(self, repo: FakeJobRepo) -> None:
        self.jobs = repo

    def commit(self) -> None:
        pass

    def rollback(self) -> None:
        pass

    def __enter__(self) -> FakeImportingUow:
        return self

    def __exit__(self, *exc: object) -> None:
        pass
