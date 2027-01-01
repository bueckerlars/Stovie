"""Import jobs (SPEC 3.2): keep the sources, extract in the worker, review, save with the sources."""

from __future__ import annotations

import json
import time
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass, replace
from decimal import Decimal
from typing import Any
from uuid import UUID

import structlog

from stovie.modules.identity.api import Actor, Role
from stovie.modules.importing.application.limits import AI_JOBS_PER_HOUR, use_ai
from stovie.modules.importing.application.ports import (
    MAX_TEXT_CHARS,
    MIN_PDF_TEXT,
    GenerateRequest,
    ImportFailed,
    ImportingUow,
    NoVisionModel,
    PdfReader,
)
from stovie.modules.importing.application.use_cases import (
    MAX_IMAGE_BYTES,
    ImportPreview,
    ImportService,
    SaveResult,
    prepare_images,
)
from stovie.modules.importing.domain.job import (
    AssetKind,
    ImportJob,
    JobError,
    JobStatus,
    SourceAsset,
    SourceType,
)
from stovie.modules.recipes import api as recipes
from stovie.modules.recipes.api import IngredientInput, RecipeDraft, StepIngredients
from stovie.platform.kernel.errors import (
    ConflictError,
    NotFoundError,
    RateLimitedError,
    ValidationFailed,
)
from stovie.platform.kernel.ids import Clock, IdGenerator
from stovie.platform.storage.blob import BlobStorage

log = structlog.get_logger()

__all__ = ["AI_JOBS_PER_HOUR", "ImportJobs", "JobView", "Source"]

_ORIGIN = {
    SourceType.URL: "import_url",
    SourceType.TEXT: "import_text",
    SourceType.IMAGE: "import_image",
    SourceType.PDF: "import_pdf",
    SourceType.GENERATE: "ai_generated",
}
_UNEXPECTED = JobError("import_failed", "Der Import ist fehlgeschlagen. Bitte versuche es erneut.")
_CRASHED = JobError("import_crashed", "Der Import wurde zweimal abgebrochen. Bitte prüfe die Datei.")
MAX_REQUEST_BYTES = 60_000  # bounds what a recipe to refine can cost
MAX_ATTEMPTS = 2  # a source that crashes the worker must not loop


@dataclass(frozen=True)
class Source:
    """Exactly one of them."""

    url: str | None = None
    text: str | None = None
    files: Sequence[bytes] = ()
    request: GenerateRequest | None = None


@dataclass(frozen=True)
class JobView:
    job: ImportJob
    assets: list[SourceAsset]
    preview: ImportPreview | None  # in review
    request: GenerateRequest | None = None  # of a generated recipe


def _json(value: RecipeDraft | GenerateRequest) -> dict[str, Any]:
    data: dict[str, Any] = json.loads(json.dumps(asdict(value), default=str))  # Decimal as text
    return data


def _encode(p: ImportPreview) -> dict[str, Any]:
    draft = _json(p.draft)
    return {"draft": draft, "image_url": p.image_url, "duplicate_of": p.duplicate_of and str(p.duplicate_of)}


def _draft(data: dict[str, Any]) -> RecipeDraft:
    d = dict(data)

    def dec(x: str | None) -> Decimal | None:
        return None if x is None else Decimal(x)

    d["ingredients"] = [
        IngredientInput(**(i | {"quantity": dec(i["quantity"]), "quantity_max": dec(i["quantity_max"])}))
        for i in d["ingredients"]
    ]
    d["step_ingredients"] = [
        None if s is None else StepIngredients(tuple(s["lines"]), tuple(s["groups"]))
        for s in d["step_ingredients"]
    ]
    return RecipeDraft(**d)


def _decode(data: dict[str, Any]) -> ImportPreview:
    duplicate = data["duplicate_of"]
    return ImportPreview(_draft(data["draft"]), data["image_url"], UUID(duplicate) if duplicate else None)


class ImportJobs:
    def __init__(
        self,
        uow: Callable[[], ImportingUow],
        blobs: BlobStorage,
        imports: ImportService,
        pdf: PdfReader,
        clock: Clock,
        ids: IdGenerator,
    ) -> None:
        self._uow, self._blobs, self._imports, self._pdf = uow, blobs, imports, pdf
        self._clock, self._ids = clock, ids

    def submit(self, source: Source, actor: Actor, *, replaces: UUID | None = None) -> ImportJob:
        """Stores the sources and queues the job. Raises ValidationFailed, NotFoundError (no model)."""
        now = self._clock.now()
        job_id = self._ids.new_id()
        # A link needs the model only if its page has no structured data: the worker finds out.
        needs_ai = not source.url
        if needs_ai and not self._imports.model_extractor:
            raise NotFoundError()  # before any file is written
        assets: list[SourceAsset] = []
        try:
            kind = self._keep(source, job_id, assets)
            job = ImportJob(
                job_id, kind, JobStatus.QUEUED, actor.id, now, now, used_ai=needs_ai, replaces=replaces
            )
            with self._uow() as uow:
                if needs_ai:
                    use_ai(uow, actor.id, now)
                uow.jobs.add(job)
                for a in assets:
                    uow.jobs.add_asset(a)
                uow.commit()
        except Exception:
            self._delete_blobs(assets)
            raise
        return job

    def _keep(self, source: Source, job_id: UUID, assets: list[SourceAsset]) -> SourceType:
        """Adds the sources to `assets`, one by one, so that the caller can delete them again."""
        if source.url:
            # As given: `normalise_url` drops parameters a page may need.
            assets.append(SourceAsset(self._ids.new_id(), job_id, AssetKind.URL, url=source.url.strip()))
            return SourceType.URL
        if source.text is not None:
            text = source.text.strip()
            if not text or len(text) > MAX_TEXT_CHARS:
                raise ValidationFailed(f"Bitte 1 bis {MAX_TEXT_CHARS} Zeichen Text einfügen.")
            assets.append(self._file(job_id, AssetKind.TEXT, text.encode(), "text/plain"))
            return SourceType.TEXT
        if source.request is not None:
            data = json.dumps(_json(source.request), ensure_ascii=False).encode()
            if len(data) > MAX_REQUEST_BYTES:
                raise ValidationFailed("Das Rezept ist zu lang für die KI.")
            assets.append(self._file(job_id, AssetKind.REQUEST, data, "application/json"))
            return SourceType.GENERATE
        if source.files and source.files[0].startswith(b"%PDF-"):
            if len(source.files) != 1:
                raise ValidationFailed("Bitte ein PDF allein hochladen.")
            if len(source.files[0]) > MAX_IMAGE_BYTES:
                raise ValidationFailed("Die Datei ist größer als 15 MB.", code="file_too_large")
            assets.append(self._file(job_id, AssetKind.PDF, source.files[0], "application/pdf"))
            return SourceType.PDF
        for page, img in enumerate(prepare_images(list(source.files)), 1):
            assets.append(self._file(job_id, AssetKind.IMAGE, img, "image/webp", page))
        return SourceType.IMAGE

    def _file(
        self, job_id: UUID, kind: AssetKind, data: bytes, mime: str, page: int | None = None
    ) -> SourceAsset:
        blob = self._blobs.put(data)
        return SourceAsset(self._ids.new_id(), job_id, kind, mime, blob_path=blob, page_no=page)

    def _delete_blobs(self, assets: Sequence[SourceAsset]) -> None:
        for a in assets:
            if a.blob_path:
                self._blobs.delete(a.blob_path)

    def run_next(self) -> bool:
        """Claims the oldest queued job and extracts it. False if there was none."""
        with self._uow() as uow:
            job = uow.jobs.claim_next(self._clock.now())
            uow.commit()
        if job is None:
            return False
        with self._uow() as uow:
            assets = uow.jobs.assets(job.id)
        structlog.contextvars.bind_contextvars(import_job_id=str(job.id))
        try:
            preview = self._extract(job, assets)
            job.to_review(_encode(preview), preview.used_ai, self._clock.now())
        except (ValidationFailed, RateLimitedError) as e:  # ImportFailed and limits: German detail for the UI
            job.fail(JobError(e.code, e.detail or e.title), self._clock.now())
        except Exception as e:
            log.warning("import_job_failed", error=type(e).__name__)
            job.fail(_UNEXPECTED, self._clock.now())
        finally:
            structlog.contextvars.unbind_contextvars("import_job_id")
        with self._uow() as uow:
            uow.jobs.update(job)
            uow.commit()
        return True

    def recover(self) -> None:
        """At worker start: jobs left in extracting go back to the queue, or fail after MAX_ATTEMPTS."""
        with self._uow() as uow:
            for job in uow.jobs.running():
                if job.attempts >= MAX_ATTEMPTS:
                    job.fail(_CRASHED, self._clock.now())
                else:
                    job.requeue(self._clock.now())
                log.warning("import_job_recovered", import_job_id=str(job.id), status=job.status)
                uow.jobs.update(job)
            uow.commit()

    def queued(self) -> int:
        with self._uow() as uow:
            return uow.jobs.count_queued()

    def _extract(self, job: ImportJob, assets: list[SourceAsset]) -> ImportPreview:
        actor = Actor(job.created_by, Role.MEMBER)  # only the id is used: tags and duplicates it may read
        if job.source_type is SourceType.URL:
            url = next(a.url for a in assets if a.url)

            def before_ai() -> None:
                if job.used_ai:  # counted before the worker died: a restart is not a second use
                    return
                with self._uow() as uow:
                    use_ai(uow, actor.id, self._clock.now())
                    job.used_ai = True
                    uow.jobs.update(job)
                    uow.commit()

            return self._imports.preview(url, actor, before_ai=before_ai)
        if job.source_type is SourceType.PDF:
            return self._read_pdf(job, assets, actor)
        if job.source_type is SourceType.GENERATE:
            request = self._request(assets)
            if request is None:
                raise ImportFailed("Die Vorgaben zu diesem Rezept fehlen.")
            return self._imports.preview_generated(request, actor)
        files = [self._blobs.get(a.blob_path) for a in assets if a.blob_path]
        if job.source_type is SourceType.TEXT:
            return self._imports.preview_text(files[0].decode(), actor)
        return self._imports.preview_images(files, actor)

    def _request(self, assets: Sequence[SourceAsset]) -> GenerateRequest | None:
        blob = next((a.blob_path for a in assets if a.kind is AssetKind.REQUEST), None)
        if blob is None:
            return None
        data = json.loads(self._blobs.get(blob))
        return GenerateRequest(**data | {"refine": _draft(data["refine"]) if data["refine"] else None})

    def replace(
        self, old_id: UUID, change: Callable[[GenerateRequest], GenerateRequest], actor: Actor
    ) -> ImportJob:
        """Asks again with a changed request. The draft is hidden once the new one is ready and goes with
        it: the model may fail, and the draft may still be open in a form."""
        old = self.get(old_id, actor)
        if old.request is None:
            raise NotFoundError()
        if old.job.status is not JobStatus.REVIEW:
            raise ConflictError("Dieser Vorschlag wartet nicht auf die Prüfung.")
        return self.submit(Source(request=change(old.request)), actor, replaces=old_id)

    def _read_pdf(self, job: ImportJob, assets: list[SourceAsset], actor: Actor) -> ImportPreview:
        """Text layer to the text model; a scan (too little text) goes as page images to a vision model."""
        pdf = next(a for a in assets if a.kind is AssetKind.PDF and a.blob_path)
        texts, pages = [], []
        for text, image in self._pdf.pages(self._blobs.get(pdf.blob_path or "")):
            texts.append(text.strip())
            pages.append(recipes.process_image(image))
        if not any(a.kind is AssetKind.PAGE for a in assets):  # a retry keeps the first rendering
            stored = [self._file(job.id, AssetKind.PAGE, p, "image/webp", n) for n, p in enumerate(pages, 1)]
            with self._uow() as uow:
                for a in stored:
                    uow.jobs.add_asset(a)
                uow.commit()
        text = "\n\n".join(t for t in texts if t)
        if len(text) >= MIN_PDF_TEXT:
            preview = self._imports.preview_text(text[:MAX_TEXT_CHARS], actor)
        else:
            try:
                preview = self._imports.preview_images(pages, actor)
            except NoVisionModel:
                raise NoVisionModel("Für gescannte PDFs ist ein Bildmodell nötig.") from None
        return replace(preview, draft=replace(preview.draft, origin="import_pdf"))

    def _own(self, uow: ImportingUow, job_id: UUID, actor: Actor) -> ImportJob:
        job = uow.jobs.get(job_id)
        if job is None or job.created_by != actor.id:
            raise NotFoundError()
        return job

    def get(self, job_id: UUID, actor: Actor) -> JobView:
        with self._uow() as uow:
            job = self._own(uow, job_id, actor)
            assets = uow.jobs.assets(job_id)
        preview = _decode(job.draft_json) if job.draft_json and job.status is JobStatus.REVIEW else None
        shown = [a for a in assets if a.kind is not AssetKind.REQUEST]
        return JobView(job, shown, preview, self._request(assets))

    def list_open(self, actor: Actor) -> list[ImportJob]:
        """Without drafts another one has taken the place of."""
        with self._uow() as uow:
            jobs = uow.jobs.open_jobs(actor.id)
        replaced = {j.replaces for j in jobs if j.status is JobStatus.REVIEW}
        return [j for j in jobs if j.id not in replaced]

    def _delete_replaced(self, uow: ImportingUow, job: ImportJob) -> list[SourceAsset]:
        """Deletes the drafts before the saved `job`, except one that another open job may still lead back
        to. Returns their files, to delete after the commit."""
        assets: list[SourceAsset] = []
        while job.replaces and (old := uow.jobs.get(job.replaces)):
            needed = {j.replaces for j in uow.jobs.open_jobs(job.created_by)}  # `job` is not among them
            if old.created_by != job.created_by or not old.discardable or old.id in needed:
                break
            assets += uow.jobs.assets(old.id)
            uow.jobs.delete(old.id)
            job = old
        return assets

    def confirm(
        self, job_id: UUID, draft: RecipeDraft, actor: Actor, *, keep_image: bool = True
    ) -> SaveResult:
        """Saves the reviewed draft as a recipe that keeps the job's sources. Only one call wins."""
        with self._uow() as uow:
            job = self._own(uow, job_id, actor)
            # Claimed before saving, like the worker claims a job: a second confirm cannot save again.
            now = self._clock.now()
            if not job.draft_json or not uow.jobs.move(job_id, JobStatus.REVIEW, JobStatus.DONE, now):
                raise ConflictError("Dieser Import wartet nicht auf die Prüfung.")
            uow.commit()
        # From the job, never from the client.
        image_url = _decode(job.draft_json).image_url if keep_image else None
        try:
            result = self._imports.save(replace(draft, origin=_ORIGIN[job.source_type]), image_url, actor)
        except Exception:
            with self._uow() as uow:  # nothing saved: the draft can be confirmed again
                uow.jobs.move(job_id, JobStatus.DONE, JobStatus.REVIEW, self._clock.now())
                uow.commit()
            raise
        # The job stays done even if this fails: the recipe exists, the sources just stay unlinked.
        with self._uow() as uow:
            job.status, job.recipe_id, job.updated_at = JobStatus.DONE, result.id, self._clock.now()
            uow.jobs.update(job)
            uow.jobs.link_assets(job_id, result.id)
            replaced = self._delete_replaced(uow, job)
            uow.commit()
        self._delete_blobs(replaced)
        return result

    def retry(self, job_id: UUID, actor: Actor) -> ImportJob:
        with self._uow() as uow:
            job = self._own(uow, job_id, actor)
            # Claimed before counting, so that two retries of one job cannot both count.
            if not uow.jobs.move(job_id, JobStatus.FAILED, JobStatus.QUEUED, self._clock.now()):
                raise ConflictError("Nur fehlgeschlagene Importe können wiederholt werden.")
            if job.source_type is SourceType.URL:  # a link counts in the worker, if it needs the model
                job.used_ai = False  # asking again is a new use
            else:
                use_ai(uow, actor.id, self._clock.now())
            job.requeue(self._clock.now())
            job.attempts = 0  # they count crashes, not answers the user did not get
            uow.jobs.update(job)
            uow.commit()
        return job

    def wait(self, job_id: UUID, actor: Actor, timeout_s: float = 120) -> ImportPreview:
        """For the deprecated synchronous endpoints: the preview once the worker is done.
        Raises the job's error; a job still running after `timeout_s` stays in the open imports."""
        deadline = time.monotonic() + timeout_s
        while True:
            view = self.get(job_id, actor)
            if view.preview:
                return view.preview
            if view.job.error:
                raise ImportFailed(view.job.error.detail, code=view.job.error.code)
            if time.monotonic() > deadline:
                detail = "Der Import dauert länger. Du findest ihn unter „Offene Importe“."
                raise ImportFailed(detail, code="import_pending")
            time.sleep(0.25)

    def source(self, asset_id: UUID, actor: Actor) -> tuple[SourceAsset, bytes]:
        """A kept file, for the job's owner or anyone who may read the recipe it was saved as."""
        with self._uow() as uow:
            asset = uow.jobs.get_asset(asset_id)
            job = uow.jobs.get(asset.import_job_id) if asset else None
        if asset is None or asset.kind is AssetKind.REQUEST:
            raise NotFoundError()
        if job is None or not asset.blob_path or not self._may_see(job, asset, actor):
            raise NotFoundError()
        try:
            return asset, self._blobs.get(asset.blob_path)
        except KeyError:
            raise NotFoundError() from None

    def _may_see(self, job: ImportJob, asset: SourceAsset, actor: Actor) -> bool:
        if job.created_by == actor.id:
            return True
        return asset.recipe_id is not None and recipes.can_read(asset.recipe_id, actor)

    def recipe_sources(self, recipe_id: UUID, actor: Actor) -> list[SourceAsset]:
        if not recipes.can_read(recipe_id, actor):
            raise NotFoundError()
        with self._uow() as uow:
            found = uow.jobs.recipe_assets(recipe_id)
        return [a for a in found if a.kind is not AssetKind.REQUEST]

    def discard(self, job_id: UUID, actor: Actor) -> None:
        """Deletes the job and its sources. Not while it runs, and not once saved as a recipe. A draft it
        took the place of is listed again."""
        with self._uow() as uow:
            job = self._own(uow, job_id, actor)
            if not job.discardable:
                raise ConflictError("Dieser Import kann gerade nicht verworfen werden.")
            assets = uow.jobs.assets(job_id)
            uow.jobs.delete(job_id)
            uow.commit()
        self._delete_blobs(assets)
