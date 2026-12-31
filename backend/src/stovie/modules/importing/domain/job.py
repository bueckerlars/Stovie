"""Import jobs and their kept sources (SPEC 3.2, 6). Stdlib only.

queued → extracting → review → done, or extracting → failed; failed → queued again on retry.
A worker that died mid-job puts it back: extracting → queued.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import UUID

from stovie.platform.kernel.errors import ConflictError


class JobStatus(StrEnum):
    QUEUED = "queued"
    EXTRACTING = "extracting"
    REVIEW = "review"
    DONE = "done"
    FAILED = "failed"


OPEN = (JobStatus.QUEUED, JobStatus.EXTRACTING, JobStatus.REVIEW, JobStatus.FAILED)

_NEXT = {
    JobStatus.QUEUED: {JobStatus.EXTRACTING},
    JobStatus.EXTRACTING: {JobStatus.REVIEW, JobStatus.FAILED, JobStatus.QUEUED},
    JobStatus.REVIEW: {JobStatus.DONE},
    JobStatus.FAILED: {JobStatus.QUEUED},
    JobStatus.DONE: set[JobStatus](),
}


class SourceType(StrEnum):
    URL = "url"
    TEXT = "text"
    IMAGE = "image"
    PDF = "pdf"
    GENERATE = "generate"  # not an import: a recipe the model invents (ADR-0027)


class AssetKind(StrEnum):
    URL = "url"
    TEXT = "text"
    IMAGE = "image"
    PDF = "pdf"
    PAGE = "page"  # a rendered PDF page
    REQUEST = "request"  # what a generated recipe was asked for, as JSON; not an original to show


@dataclass(frozen=True)
class JobError:
    """The `code` and German `detail` of the import problem; never a model's message."""

    code: str
    detail: str


@dataclass
class ImportJob:
    id: UUID
    source_type: SourceType
    status: JobStatus
    created_by: UUID
    created_at: datetime
    updated_at: datetime
    error: JobError | None = None
    draft_json: dict[str, Any] | None = None  # the preview, as the application layer encodes it
    recipe_id: UUID | None = None
    attempts: int = 0
    used_ai: bool = False
    replaces: UUID | None = None  # the draft this one takes the place of, once it is ready

    def _move(self, to: JobStatus, now: datetime) -> None:
        if to not in _NEXT[self.status]:
            raise ConflictError("Der Import ist dafür im falschen Zustand.")
        self.status, self.updated_at = to, now

    def start(self, now: datetime) -> None:
        self._move(JobStatus.EXTRACTING, now)
        self.attempts += 1

    def to_review(self, draft_json: dict[str, Any], used_ai: bool, now: datetime) -> None:
        self._move(JobStatus.REVIEW, now)
        self.draft_json, self.used_ai, self.error = draft_json, self.used_ai or used_ai, None

    def fail(self, error: JobError, now: datetime) -> None:
        self._move(JobStatus.FAILED, now)
        self.error = error

    def requeue(self, now: datetime) -> None:
        """Retry after a failure, or after a worker died mid-job."""
        self._move(JobStatus.QUEUED, now)
        self.error = None

    def done(self, recipe_id: UUID, now: datetime) -> None:
        self._move(JobStatus.DONE, now)
        self.recipe_id = recipe_id

    @property
    def discardable(self) -> bool:
        """Not while the worker holds it, and never after its sources belong to a recipe."""
        return self.status in (JobStatus.QUEUED, JobStatus.REVIEW, JobStatus.FAILED)


@dataclass(frozen=True)
class SourceAsset:
    """One kept original: a link (`url`) or a stored file (`blob_path`)."""

    id: UUID
    import_job_id: UUID
    kind: AssetKind
    mime: str | None = None
    url: str | None = None
    blob_path: str | None = None
    page_no: int | None = None
    recipe_id: UUID | None = None  # set when the job is confirmed
