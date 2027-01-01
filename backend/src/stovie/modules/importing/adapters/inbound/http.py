"""HTTP adapter: import jobs under /imports; /ai/generate and /ai/refine, which submit such a job;
/import/url and /import/save; deprecated /import/text and /import/images, which wait for their job like
the synchronous import of stage 1 did."""

from __future__ import annotations

from dataclasses import asdict, replace
from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Query, Response, Security, UploadFile
from fastapi.security import HTTPBearer
from pydantic import BaseModel, ConfigDict, Field

from stovie.modules.identity.api import Actor, ApiScope, CurrentActor, accepts_token
from stovie.modules.importing.application.jobs import ImportJobs, JobView, Source
from stovie.modules.importing.application.limits import DEFAULT, AiLimits
from stovie.modules.importing.application.ports import (
    MAX_IMPORT_IMAGES,
    MAX_TEXT_CHARS,
    GenerateRequest,
    ImportFailed,
    NoRecipeFound,
)
from stovie.modules.importing.application.use_cases import MAX_IMAGE_BYTES, ImportPreview, ImportService
from stovie.modules.importing.domain.job import ImportJob, SourceAsset
from stovie.modules.recipes.api import IngredientInput, RecipeDraft, StepIngredients
from stovie.platform.http.app import API_PREFIX, get_container
from stovie.platform.kernel.container import Container
from stovie.platform.kernel.errors import NotFoundError, ValidationFailed


def service(c: Annotated[Container, Depends(get_container)]) -> ImportService:
    return c.get(ImportService)


Svc = Annotated[ImportService, Depends(service)]


def jobs_service(c: Annotated[Container, Depends(get_container)]) -> ImportJobs:
    return c.get(ImportJobs)


Jobs = Annotated[ImportJobs, Depends(jobs_service)]


def limits_service(c: Annotated[Container, Depends(get_container)]) -> AiLimits:
    return c.get(AiLimits)


Limits = Annotated[AiLimits, Depends(limits_service)]
MonthlyLimit = Annotated[int, Field(ge=0, le=1_000_000)] | None


def a_user(user_id: UUID) -> UUID:
    if user_id == DEFAULT:  # the default has its own route
        raise NotFoundError()
    return user_id


UserId = Annotated[UUID, Depends(a_user)]


class Req(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ImportUrlIn(Req):
    url: Annotated[str, Field(max_length=2000, pattern=r"^https?://\S+$")]


class ImportTextIn(Req):
    text: str = Field(min_length=1, max_length=MAX_TEXT_CHARS)


class IngredientDto(BaseModel):
    raw_text: str = Field("", max_length=500)
    quantity: Annotated[float, Field(ge=0, le=1_000_000)] | None = None
    quantity_max: Annotated[float, Field(ge=0, le=1_000_000)] | None = None
    unit: str | None = Field(None, max_length=32)
    name: str = Field("", max_length=200)
    note: str | None = Field(None, max_length=300)
    group: str | None = Field(None, max_length=100)


class DraftDto(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = Field(None, max_length=5000)
    servings: int | None = Field(None, ge=1, le=1000)
    prep_min: int | None = Field(None, ge=0, le=100_000)
    cook_min: int | None = Field(None, ge=0, le=100_000)
    ingredients: list[IngredientDto] = Field(default_factory=list, max_length=200)
    steps: list[Annotated[str, Field(max_length=5000)]] = Field(default_factory=list, max_length=100)
    tags: list[Annotated[str, Field(max_length=50)]] = Field(default_factory=list, max_length=30)
    source_url: str | None = Field(None, max_length=2000)
    source_text: str | None = Field(None, max_length=2000)
    note: str | None = Field(None, max_length=5000)
    origin: str = "import_url"
    step_ingredients: list[StepIngredients | None] = Field(default_factory=list, max_length=100)

    def to_draft(self) -> RecipeDraft:
        def dec(x: float | None) -> Decimal | None:
            return None if x is None else Decimal(str(x))

        return RecipeDraft(
            title=self.title,
            description=self.description,
            servings=self.servings,
            prep_min=self.prep_min,
            cook_min=self.cook_min,
            ingredients=[
                IngredientInput(
                    i.raw_text, dec(i.quantity), dec(i.quantity_max), i.unit, i.name, i.note, i.group
                )
                for i in self.ingredients
            ],
            steps=self.steps,
            tags=self.tags,
            source_url=self.source_url,
            source_text=self.source_text,
            note=self.note,
            origin=self.origin,
            step_ingredients=self.step_ingredients,
        )

    @classmethod
    def of(cls, d: RecipeDraft) -> DraftDto:
        def flt(x: Decimal | None) -> float | None:
            return None if x is None else float(x)

        return cls(
            title=d.title,
            description=d.description,
            servings=d.servings,
            prep_min=d.prep_min,
            cook_min=d.cook_min,
            ingredients=[
                IngredientDto(
                    raw_text=i.raw_text,
                    quantity=flt(i.quantity),
                    quantity_max=flt(i.quantity_max),
                    unit=i.unit,
                    name=i.name,
                    note=i.note,
                    group=i.group,
                )
                for i in d.ingredients
            ],
            steps=list(d.steps),
            tags=list(d.tags),
            source_url=d.source_url,
            source_text=d.source_text,
            note=d.note,
            origin=d.origin,
        )


class ImportUrlOut(BaseModel):
    draft: DraftDto
    image_url: str | None
    duplicate_of: UUID | None


def _out(p: ImportPreview) -> ImportUrlOut:
    return ImportUrlOut(draft=DraftDto.of(p.draft), image_url=p.image_url, duplicate_of=p.duplicate_of)


class SaveIn(Req):
    draft: DraftDto
    image_url: str | None = Field(None, max_length=2000)


class SaveOut(BaseModel):
    id: UUID
    image_error: str | None = None


class ConfirmIn(Req):
    draft: DraftDto
    keep_image: bool = True  # adopt the page image of a link import


class ErrorOut(BaseModel):
    code: str
    detail: str


class SourceOut(BaseModel):
    id: UUID
    kind: str  # url | text | image
    mime: str | None
    page_no: int | None
    url: str  # the link itself, or where to fetch the kept file


class ImportJobOut(BaseModel):
    id: UUID
    source_type: str  # url | text | image | pdf | generate
    status: str  # queued | extracting | review | done | failed
    error: ErrorOut | None
    title: str | None  # of the draft, once in review
    recipe_id: UUID | None
    created_at: datetime
    updated_at: datetime


class GenerateSpec(Req):
    ingredients: list[Annotated[str, Field(min_length=1, max_length=60)]] = Field(min_length=1, max_length=40)
    cuisine: str = Field("", max_length=40)
    max_minutes: int | None = Field(None, ge=5, le=600)
    servings: int | None = Field(None, ge=1, le=24)
    diet: Literal["", "vegetarisch", "vegan"] = ""
    extra_items: int = Field(0, ge=0, le=2)  # ingredients to buy in addition
    avoid_titles: list[Annotated[str, Field(max_length=200)]] = Field(default_factory=list, max_length=5)


class GenerateIn(GenerateSpec):
    replaces: UUID | None = None  # a generated draft in review, hidden once the new one is ready


class RefineIn(Req):
    import_job_id: UUID  # the generated draft in review, hidden once the new one is ready
    draft: DraftDto  # as edited in the form
    wish: str = Field(min_length=1, max_length=200)


class ImportJobDetailOut(ImportJobOut):
    sources: list[SourceOut]
    request: GenerateSpec | None  # what a generated recipe was asked for
    replaces: UUID | None  # the draft this one takes the place of
    draft: DraftDto | None  # in review
    image_url: str | None
    duplicate_of: UUID | None


def _source(a: SourceAsset) -> SourceOut:
    url = a.url or f"{API_PREFIX}/imports/sources/{a.id}"
    return SourceOut(id=a.id, kind=a.kind, mime=a.mime, page_no=a.page_no, url=url)


def _job(j: ImportJob) -> ImportJobOut:
    error = ErrorOut(code=j.error.code, detail=j.error.detail) if j.error else None
    title = (j.draft_json or {}).get("draft", {}).get("title")
    return ImportJobOut(
        id=j.id,
        source_type=j.source_type,
        status=j.status,
        error=error,
        title=title,
        recipe_id=j.recipe_id,
        created_at=j.created_at,
        updated_at=j.updated_at,
    )


def _detail(v: JobView) -> ImportJobDetailOut:
    p = v.preview
    return ImportJobDetailOut(
        **_job(v.job).model_dump(),
        sources=[_source(a) for a in v.assets],
        request=GenerateSpec.model_validate(
            {k: x for k, x in asdict(v.request).items() if k in GenerateSpec.model_fields}
        )
        if v.request
        else None,
        replaces=v.job.replaces,
        draft=DraftDto.of(p.draft) if p else None,
        image_url=p.image_url if p else None,
        duplicate_of=p.duplicate_of if p else None,
    )


def _read(files: list[UploadFile]) -> list[bytes]:
    # One more than allowed is enough to reject; never more than the limit per file into memory.
    return [f.file.read(MAX_IMAGE_BYTES + 1) for f in files[: MAX_IMPORT_IMAGES + 1]]


def _synchronously(jobs: ImportJobs, source: Source, actor: Actor) -> ImportUrlOut:
    """Stage-1 behaviour on top of a job. The old clients save with /import/save, so the job goes."""
    job = jobs.submit(source, actor)
    try:
        preview = jobs.wait(job.id, actor)
    except ImportFailed as e:
        if e.code != "import_pending":
            jobs.discard(job.id, actor)
        raise
    jobs.discard(job.id, actor)
    return _out(preview)


def build_router() -> APIRouter:
    router = APIRouter(prefix="/import", tags=["importing"])

    @router.post("/url")
    def import_url(body: ImportUrlIn, svc: Svc, jobs: Jobs, actor: CurrentActor) -> ImportUrlOut:
        try:
            return _out(svc.preview(body.url, actor))
        except NoRecipeFound:
            if not svc.model_extractor:
                raise
        return _synchronously(jobs, Source(url=body.url), actor)  # the model reads the page

    @router.post("/text", deprecated=True)
    def import_text(body: ImportTextIn, jobs: Jobs, actor: CurrentActor) -> ImportUrlOut:
        """Use POST /imports."""
        return _synchronously(jobs, Source(text=body.text), actor)

    @router.post("/images", deprecated=True)
    def import_images(
        actor: CurrentActor, jobs: Jobs, files: Annotated[list[UploadFile], File()]
    ) -> ImportUrlOut:
        """Use POST /imports."""
        return _synchronously(jobs, Source(files=_read(files)), actor)

    @router.post("/save", status_code=201)
    def save(body: SaveIn, svc: Svc, actor: CurrentActor) -> SaveOut:
        r = svc.save(body.draft.to_draft(), body.image_url, actor)
        return SaveOut(id=r.id, image_error=r.image_error)

    return router


def build_jobs_router() -> APIRouter:
    router = APIRouter(prefix="/imports", tags=["importing"])

    @router.post(
        "",
        status_code=202,
        openapi_extra=accepts_token(ApiScope.IMPORTS_CREATE),
        dependencies=[Security(HTTPBearer(auto_error=False))],  # documents the token in OpenAPI
    )
    def submit(
        actor: CurrentActor,
        jobs: Jobs,
        url: Annotated[str | None, Form(max_length=2000, pattern=r"^https?://\S+$")] = None,
        text: Annotated[str | None, Form(max_length=MAX_TEXT_CHARS)] = None,
        files: Annotated[list[UploadFile] | None, File()] = None,
    ) -> ImportJobDetailOut:
        """Exactly one of `url`, `text` or `files` (images). The worker extracts; poll GET /imports/{id}.
        Also takes `Authorization: Bearer` with a personal API token holding `imports:create`."""
        if sum(x is not None for x in (url, text, files)) != 1:
            raise ValidationFailed("Bitte genau eine Quelle angeben: Link, Text oder Dateien.")
        job = jobs.submit(Source(url=url, text=text, files=_read(files or [])), actor)
        return _detail(jobs.get(job.id, actor))

    @router.get("")
    def open_jobs(actor: CurrentActor, jobs: Jobs) -> list[ImportJobOut]:
        """Own imports that are not saved yet, newest first."""
        return [_job(j) for j in jobs.list_open(actor)]

    # Before /{job_id}.
    @router.get("/sources")
    def recipe_sources(
        recipe_id: Annotated[UUID, Query()], actor: CurrentActor, jobs: Jobs
    ) -> list[SourceOut]:
        return [_source(a) for a in jobs.recipe_sources(recipe_id, actor)]

    @router.get("/sources/{asset_id}")
    def source_file(asset_id: UUID, actor: CurrentActor, jobs: Jobs) -> Response:
        asset, data = jobs.source(asset_id, actor)
        mime = asset.mime or "application/octet-stream"
        inline = mime.startswith("image/") or mime == "text/plain"
        return Response(
            data,
            media_type=f"{mime}; charset=utf-8" if mime == "text/plain" else mime,
            headers={
                "Content-Disposition": "inline" if inline else f'attachment; filename="{asset.id}"',
                "X-Content-Type-Options": "nosniff",
                "Cache-Control": "private, max-age=31536000, immutable",  # kept files never change
            },
        )

    @router.get("/{job_id}")
    def get_job(job_id: UUID, actor: CurrentActor, jobs: Jobs) -> ImportJobDetailOut:
        return _detail(jobs.get(job_id, actor))

    @router.post("/{job_id}/confirm", status_code=201)
    def confirm(job_id: UUID, body: ConfirmIn, actor: CurrentActor, jobs: Jobs) -> SaveOut:
        r = jobs.confirm(job_id, body.draft.to_draft(), actor, keep_image=body.keep_image)
        return SaveOut(id=r.id, image_error=r.image_error)

    @router.post("/{job_id}/retry", status_code=202)
    def retry(job_id: UUID, actor: CurrentActor, jobs: Jobs) -> ImportJobOut:
        return _job(jobs.retry(job_id, actor))

    @router.delete("/{job_id}", status_code=204)
    def discard(job_id: UUID, actor: CurrentActor, jobs: Jobs) -> Response:
        jobs.discard(job_id, actor)
        return Response(status_code=204)

    return router


class AiUsageOut(BaseModel):
    used: int
    limit: int | None  # null: unlimited; 0: blocked
    resets_at: datetime


class UserAiUsageOut(BaseModel):
    user_id: UUID
    used: int
    limit: int | None
    has_own_limit: bool


class AiLimitsOut(BaseModel):
    default_limit: int | None
    users: list[UserAiUsageOut]
    resets_at: datetime


class DefaultLimitIn(Req):
    default_limit: MonthlyLimit


class UserLimitIn(Req):
    limit: MonthlyLimit


def build_ai_limits_router() -> APIRouter:
    """The admin's side of the monthly limit; not found for everyone else."""
    router = APIRouter(prefix="/admin/ai-limits", tags=["ai"])

    @router.get("")
    def overview(actor: CurrentActor, limits: Limits) -> AiLimitsOut:
        """The default and this month's use of everyone who used a model or has their own limit."""
        found = limits.overview(actor)
        users = [UserAiUsageOut(**asdict(u)) for u in found.users]
        return AiLimitsOut(default_limit=found.default_limit, users=users, resets_at=found.resets_at)

    @router.put("", status_code=204)
    def set_default(body: DefaultLimitIn, actor: CurrentActor, limits: Limits) -> None:
        limits.set(actor, DEFAULT, body.default_limit)

    @router.put("/users/{user_id}", status_code=204)
    def set_limit(user_id: UserId, body: UserLimitIn, actor: CurrentActor, limits: Limits) -> None:
        limits.set(actor, user_id, body.limit)

    @router.delete("/users/{user_id}", status_code=204)
    def reset_limit(user_id: UserId, actor: CurrentActor, limits: Limits) -> None:
        limits.unset(actor, user_id)

    return router


def build_ai_router() -> APIRouter:
    router = APIRouter(prefix="/ai", tags=["ai"])

    @router.get("/usage")
    def usage(actor: CurrentActor, limits: Limits) -> AiUsageOut:
        """The caller's uses of the model this month."""
        mine, resets_at = limits.mine(actor)
        return AiUsageOut(used=mine.used, limit=mine.limit, resets_at=resets_at)

    @router.post("/generate", status_code=202)
    def generate(body: GenerateIn, actor: CurrentActor, jobs: Jobs) -> ImportJobDetailOut:
        """A new recipe from ingredients and constraints. Answers with a job: poll GET /imports/{id}, save
        with its confirm. 404 without a model."""
        request = GenerateRequest(**body.model_dump(exclude={"replaces"}))
        if body.replaces:
            job = jobs.replace(body.replaces, lambda _: request, actor)
        else:
            job = jobs.submit(Source(request=request), actor)
        return _detail(jobs.get(job.id, actor))

    @router.post("/refine", status_code=202)
    def refine(body: RefineIn, actor: CurrentActor, jobs: Jobs) -> ImportJobDetailOut:
        """Changes a generated draft as wished, in a new job."""
        draft = body.draft.to_draft()
        job = jobs.replace(body.import_job_id, lambda r: replace(r, refine=draft, wish=body.wish), actor)
        return _detail(jobs.get(job.id, actor))

    return router
