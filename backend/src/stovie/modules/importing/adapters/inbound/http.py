"""HTTP adapter: POST /import/url, /import/text, /import/images and /import/save."""

from __future__ import annotations

from decimal import Decimal
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, UploadFile
from pydantic import BaseModel, ConfigDict, Field

from stovie.modules.identity.api import CurrentActor
from stovie.modules.importing.application.ports import MAX_IMPORT_IMAGES, MAX_TEXT_CHARS
from stovie.modules.importing.application.use_cases import (
    MAX_IMAGE_BYTES,
    ImportPreview,
    ImportService,
    prepare_images,
)
from stovie.modules.recipes.api import IngredientInput, RecipeDraft, StepIngredients
from stovie.platform.http.app import get_container
from stovie.platform.kernel.container import Container


def service(c: Annotated[Container, Depends(get_container)]) -> ImportService:
    return c.get(ImportService)


Svc = Annotated[ImportService, Depends(service)]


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
            source_text=None,
            note=None,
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


def build_router() -> APIRouter:
    router = APIRouter(prefix="/import", tags=["importing"])

    @router.post("/url")
    def import_url(body: ImportUrlIn, svc: Svc, actor: CurrentActor) -> ImportUrlOut:
        return _out(svc.preview(body.url, actor, ai_fallback=True))

    @router.post("/text")
    def import_text(body: ImportTextIn, svc: Svc, actor: CurrentActor) -> ImportUrlOut:
        return _out(svc.preview_text(body.text, actor))

    @router.post("/images")
    def import_images(
        actor: CurrentActor, svc: Svc, files: Annotated[list[UploadFile], File()]
    ) -> ImportUrlOut:
        # One more than allowed is enough to reject; never more than the limit per file into memory.
        data = [f.file.read(MAX_IMAGE_BYTES + 1) for f in files[: MAX_IMPORT_IMAGES + 1]]
        return _out(svc.preview_images(prepare_images(data), actor))

    @router.post("/save", status_code=201)
    def save(body: SaveIn, svc: Svc, actor: CurrentActor) -> SaveOut:
        r = svc.save(body.draft.to_draft(), body.image_url, actor)
        return SaveOut(id=r.id, image_error=r.image_error)

    return router
