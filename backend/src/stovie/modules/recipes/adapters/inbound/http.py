"""Recipe routes under /api/v1: /recipes, /media, /tags, /export. Thin: parse, call the service, shape."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, File, Query, Response, UploadFile
from pydantic import BaseModel, ConfigDict, Field

from stovie.modules.identity.api import CurrentActor
from stovie.modules.recipes.application.dto import (
    ExportFormat,
    IngredientInput,
    ListItem,
    RecipeDraft,
    RecipeQuery,
    ScaledLine,
    Scope,
    Sort,
    VersionDetail,
    VersionInfo,
)
from stovie.modules.recipes.application.use_cases import MAX_IMAGE_BYTES, RecipeService
from stovie.modules.recipes.domain.model import (
    IngredientLine,
    Origin,
    RecipeImage,
    RecipeView,
    StepIngredients,
    Visibility,
)
from stovie.platform.http.app import API_PREFIX, get_container
from stovie.platform.http.paging import Page, PageParams, decode_cursor, make_page, page_params
from stovie.platform.kernel.container import Container
from stovie.platform.kernel.errors import ValidationFailed


def service(c: Annotated[Container, Depends(get_container)]) -> RecipeService:
    return c.get(RecipeService)


Svc = Annotated[RecipeService, Depends(service)]

# --- request schemas ----------------------------------------------------------------------------------


class Req(BaseModel):
    model_config = ConfigDict(extra="forbid")


Qty = Annotated[float, Field(ge=0, le=1_000_000)]


class IngredientIn(Req):
    """Send only `raw_text` to have it parsed; send `name` (and parts) to store them as given."""

    raw_text: str = Field("", max_length=500)
    quantity: Qty | None = None
    quantity_max: Qty | None = None
    unit: str | None = Field(None, max_length=32)
    name: str = Field("", max_length=200)
    note: str | None = Field(None, max_length=300)
    group: str | None = Field(None, max_length=100)

    def to_input(self) -> IngredientInput:
        def dec(x: float | None) -> Decimal | None:
            return None if x is None else Decimal(str(x))

        return IngredientInput(
            self.raw_text,
            dec(self.quantity),
            dec(self.quantity_max),
            self.unit,
            self.name,
            self.note,
            self.group,
        )


Steps = Annotated[list[Annotated[str, Field(max_length=5000)]], Field(max_length=100)]
Tags = Annotated[list[Annotated[str, Field(max_length=50)]], Field(max_length=30)]
Ingredients = Annotated[list[IngredientIn], Field(max_length=200)]


class RecipeIn(Req):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = Field(None, max_length=5000)
    servings: int | None = Field(None, ge=1, le=1000)
    prep_min: int | None = Field(None, ge=0, le=100_000)
    cook_min: int | None = Field(None, ge=0, le=100_000)
    ingredients: Ingredients = []
    steps: Steps = []
    tags: Tags = []
    source_url: str | None = Field(None, max_length=2048)
    source_text: str | None = Field(None, max_length=500)
    note: str | None = Field(None, max_length=5000)
    origin: Origin = Origin.MANUAL
    change_summary: str | None = Field(None, max_length=300)
    visibility: Visibility = Visibility.PRIVATE
    step_ingredients: list[StepIngredients | None] = Field([], max_length=100)  # parallel to steps

    def to_draft(self) -> RecipeDraft:
        return RecipeDraft(
            self.title, self.description, self.servings, self.prep_min, self.cook_min,
            [i.to_input() for i in self.ingredients], self.steps, self.tags, self.source_url,
            self.source_text, self.note, self.origin, self.change_summary, self.visibility,
            self.step_ingredients,
        )  # fmt: skip


class RecipePatchIn(Req):
    """Only the fields sent are changed; every PATCH creates a new version."""

    title: str | None = Field(None, min_length=1, max_length=200)
    description: str | None = Field(None, max_length=5000)
    servings: int | None = Field(None, ge=1, le=1000)
    prep_min: int | None = Field(None, ge=0, le=100_000)
    cook_min: int | None = Field(None, ge=0, le=100_000)
    ingredients: Ingredients | None = None
    steps: Steps | None = None
    tags: Tags | None = None
    source_url: str | None = Field(None, max_length=2048)
    source_text: str | None = Field(None, max_length=500)
    note: str | None = Field(None, max_length=5000)
    change_summary: str | None = Field(None, max_length=300)
    step_images: list[UUID | None] | None = Field(None, max_length=100)  # parallel to steps
    step_ingredients: list[StepIngredients | None] | None = Field(None, max_length=100)

    def changes(self) -> dict[str, Any]:
        out = self.model_dump(exclude_unset=True)
        if "step_ingredients" in out:
            out["step_ingredients"] = self.step_ingredients
        if "ingredients" in out:
            out["ingredients"] = [i.to_input() for i in (self.ingredients or [])]
        return out


class FavoriteIn(Req):
    favorite: bool


class VisibilityIn(Req):
    visibility: Visibility


class ImageOrderIn(Req):
    order: list[UUID] = Field(max_length=20)


# --- response schemas ---------------------------------------------------------------------------------


class IngredientOut(BaseModel):
    raw_text: str
    quantity: float | None
    quantity_max: float | None
    unit: str | None
    name: str
    note: str | None
    group: str | None

    @classmethod
    def of(cls, i: IngredientLine) -> IngredientOut:
        return cls(
            raw_text=i.raw_text,
            quantity=None if i.quantity is None else float(i.quantity),
            quantity_max=None if i.quantity_max is None else float(i.quantity_max),
            unit=i.unit, name=i.name, note=i.note, group=i.group,
        )  # fmt: skip


class ScaledOut(BaseModel):
    display: str
    quantity: str
    unit: str | None
    name: str
    note: str | None
    group: str | None

    @classmethod
    def of(cls, s: ScaledLine) -> ScaledOut:
        return cls(
            display=s.display, quantity=s.quantity, unit=s.unit, name=s.name, note=s.note, group=s.group
        )


class ImageOut(BaseModel):
    id: UUID
    url: str
    width: int
    height: int
    position: int

    @classmethod
    def of(cls, i: RecipeImage) -> ImageOut:
        return cls(
            id=i.id, url=f"{API_PREFIX}/media/{i.id}", width=i.width, height=i.height, position=i.position
        )


class StepImageOut(BaseModel):
    id: UUID
    url: str


class RecipeOut(BaseModel):
    id: UUID
    title: str
    description: str | None
    servings: int | None
    prep_min: int | None
    cook_min: int | None
    ingredients: list[IngredientOut]  # as stored (original quantities)
    scaled_ingredients: list[ScaledOut] | None = None  # only with ?servings=N
    steps: list[str]
    step_images: list[StepImageOut | None]  # one per step
    step_ingredients: list[StepIngredients | None]  # one per step, None = automatic
    tags: list[str]
    source_url: str | None
    source_text: str | None
    note: str | None
    origin: str
    is_favorite: bool  # the viewer's own
    created_at: datetime
    last_viewed_at: datetime | None  # the viewer's own
    visibility: Visibility
    is_owner: bool
    created_by_name: str | None
    version_id: UUID
    version_no: int
    images: list[ImageOut]

    @classmethod
    def of(cls, v: RecipeView, viewer: UUID, scaled: list[ScaledLine] | None = None) -> RecipeOut:
        r, c = v.recipe, v.version.content
        owner = r.created_by == viewer
        return cls(
            id=r.id, title=r.title, description=c.description, servings=c.servings, prep_min=c.prep_min,
            cook_min=c.cook_min, ingredients=[IngredientOut.of(i) for i in c.ingredients],
            scaled_ingredients=None if scaled is None else [ScaledOut.of(s) for s in scaled],
            steps=list(c.steps),
            step_images=[None if i is None else StepImageOut(id=i.id, url=f"{API_PREFIX}/media/{i.id}")
                         for i in v.step_images()],
            step_ingredients=list(c.step_ingredients) or [None] * len(c.steps),
            tags=r.tags, source_url=r.source_url, source_text=r.source_text,
            note=c.note if owner else None,  # the note is the owner's
            origin=r.origin, is_favorite=r.is_favorite, created_at=r.created_at,
            last_viewed_at=r.last_viewed_at, visibility=r.visibility, is_owner=owner,
            created_by_name=v.owner_name,
            version_id=v.version.id, version_no=v.version.version_no,
            images=[ImageOut.of(i) for i in v.images],
        )  # fmt: skip


class RecipeListItem(BaseModel):
    id: UUID
    title: str
    description: str | None
    servings: int | None
    prep_min: int | None
    cook_min: int | None
    tags: list[str]
    is_favorite: bool
    created_at: datetime
    cover_image_url: str | None
    visibility: Visibility
    is_owner: bool
    created_by_name: str | None

    @classmethod
    def of(cls, i: ListItem, viewer: UUID) -> RecipeListItem:
        return cls(
            id=i.id, title=i.title, description=i.description, servings=i.servings, prep_min=i.prep_min,
            cook_min=i.cook_min, tags=i.tags, is_favorite=i.is_favorite, created_at=i.created_at,
            cover_image_url=None if i.cover_image_id is None else f"{API_PREFIX}/media/{i.cover_image_id}",
            visibility=i.visibility, is_owner=i.created_by == viewer, created_by_name=i.created_by_name,
        )  # fmt: skip


class VersionOut(BaseModel):
    id: UUID
    version_no: int
    created_at: datetime
    created_by: UUID
    editor_name: str | None
    change_summary: str | None
    is_current: bool
    title: str

    @classmethod
    def of(cls, v: VersionInfo) -> VersionOut:
        return cls(**vars(v))


class VersionContentOut(VersionOut):
    description: str | None
    servings: int | None
    prep_min: int | None
    cook_min: int | None
    ingredients: list[IngredientOut]
    steps: list[str]
    step_image_ids: list[UUID | None]  # () = no step has one
    step_ingredients: list[StepIngredients | None]  # () = all automatic
    tags: list[str]
    source_url: str | None
    source_text: str | None
    created_by_name: str | None

    @classmethod
    def of_detail(cls, d: VersionDetail) -> VersionContentOut:
        c = d.content
        return cls(
            **vars(d.info), description=c.description, servings=c.servings, prep_min=c.prep_min,
            cook_min=c.cook_min, ingredients=[IngredientOut.of(i) for i in c.ingredients],
            steps=list(c.steps), step_image_ids=list(c.step_images),
            step_ingredients=list(c.step_ingredients),
            tags=list(c.tags), source_url=c.source_url, source_text=c.source_text,
            created_by_name=d.info.editor_name,
        )  # fmt: skip


class TagOut(BaseModel):
    name: str
    count: int


class FavoriteOut(BaseModel):
    id: UUID
    is_favorite: bool


# --- routers ------------------------------------------------------------------------------------------


def _after(cursor: str | None) -> tuple[str, UUID] | None:
    data = decode_cursor(cursor)
    if data is None:
        return None
    try:
        return str(data["k"]), UUID(str(data["id"]))
    except (KeyError, ValueError):
        raise ValidationFailed("Invalid cursor", code="invalid_cursor") from None


def _recipes_router() -> APIRouter:
    router = APIRouter(prefix="/recipes", tags=["recipes"])

    @router.get("")
    def list_recipes(
        actor: CurrentActor,
        svc: Svc,
        params: Annotated[PageParams, Depends(page_params)],
        q: Annotated[str | None, Query(max_length=200)] = None,
        tags: Annotated[list[Annotated[str, Field(max_length=50)]] | None, Query(max_length=10)] = None,
        max_time: Annotated[int | None, Query(ge=0, le=100_000)] = None,
        favorite: bool | None = None,
        sort: Sort = Sort.CREATED_DESC,
        scope: Scope = Scope.ALL,
    ) -> Page[RecipeListItem]:
        query = RecipeQuery(q, tags or [], max_time, favorite, sort, scope)
        rows = svc.search(query, params.limit, _after(params.cursor), actor)
        page = make_page(rows, params.limit, lambda i: {"k": i.sort_key, "id": i.id.hex})
        return Page(items=[RecipeListItem.of(i, actor.id) for i in page.items], next_cursor=page.next_cursor)

    @router.post("", status_code=201)
    def create(body: RecipeIn, actor: CurrentActor, svc: Svc) -> RecipeOut:
        return RecipeOut.of(svc.get(svc.create(body.to_draft(), actor.id), actor), actor.id)

    @router.get("/{recipe_id}")
    def detail(
        recipe_id: UUID,
        actor: CurrentActor,
        svc: Svc,
        servings: Annotated[int | None, Query(ge=1, le=1000)] = None,
    ) -> RecipeOut:
        view = svc.get(recipe_id, actor, mark_viewed=True)
        return RecipeOut.of(view, actor.id, None if servings is None else svc.scaled(view, servings))

    @router.patch("/{recipe_id}")
    def patch(recipe_id: UUID, body: RecipePatchIn, actor: CurrentActor, svc: Svc) -> RecipeOut:
        return RecipeOut.of(svc.update(recipe_id, body.changes(), actor), actor.id)

    @router.delete("/{recipe_id}", status_code=204)
    def delete(recipe_id: UUID, actor: CurrentActor, svc: Svc) -> Response:
        svc.delete(recipe_id, actor)
        return Response(status_code=204)

    @router.post("/{recipe_id}/duplicate", status_code=201)
    def duplicate(recipe_id: UUID, actor: CurrentActor, svc: Svc) -> RecipeOut:
        return RecipeOut.of(svc.get(svc.duplicate(recipe_id, actor), actor), actor.id)

    @router.put("/{recipe_id}/favorite")
    def favorite(recipe_id: UUID, body: FavoriteIn, actor: CurrentActor, svc: Svc) -> FavoriteOut:
        svc.set_favorite(recipe_id, body.favorite, actor)
        return FavoriteOut(id=recipe_id, is_favorite=body.favorite)

    @router.put("/{recipe_id}/visibility")
    def visibility(recipe_id: UUID, body: VisibilityIn, actor: CurrentActor, svc: Svc) -> RecipeOut:
        return RecipeOut.of(svc.set_visibility(recipe_id, body.visibility, actor), actor.id)

    @router.get("/{recipe_id}/versions")
    def versions(recipe_id: UUID, actor: CurrentActor, svc: Svc) -> Page[VersionOut]:
        return Page(items=[VersionOut.of(v) for v in svc.versions(recipe_id, actor)])

    @router.get("/{recipe_id}/versions/{version_id}")
    def version(recipe_id: UUID, version_id: UUID, actor: CurrentActor, svc: Svc) -> VersionContentOut:
        return VersionContentOut.of_detail(svc.version(recipe_id, version_id, actor))

    @router.post("/{recipe_id}/versions/{version_id}/restore")
    def restore(recipe_id: UUID, version_id: UUID, actor: CurrentActor, svc: Svc) -> RecipeOut:
        return RecipeOut.of(svc.restore(recipe_id, version_id, actor), actor.id)

    @router.post("/{recipe_id}/images", status_code=201)
    def add_image(
        recipe_id: UUID, actor: CurrentActor, svc: Svc, file: Annotated[UploadFile, File()]
    ) -> ImageOut:
        data = file.file.read(MAX_IMAGE_BYTES + 1)  # never more than the limit into memory
        return ImageOut.of(svc.add_image(recipe_id, data, actor))

    @router.post("/{recipe_id}/step-images", status_code=201)
    def add_step_image(
        recipe_id: UUID, actor: CurrentActor, svc: Svc, file: Annotated[UploadFile, File()]
    ) -> StepImageOut:
        image = svc.add_step_image(recipe_id, file.file.read(MAX_IMAGE_BYTES + 1), actor)
        return StepImageOut(id=image.id, url=f"{API_PREFIX}/media/{image.id}")

    @router.delete("/{recipe_id}/images/{image_id}", status_code=204)
    def delete_image(recipe_id: UUID, image_id: UUID, actor: CurrentActor, svc: Svc) -> Response:
        svc.delete_image(recipe_id, image_id, actor)
        return Response(status_code=204)

    @router.patch("/{recipe_id}/images")
    def reorder_images(recipe_id: UUID, body: ImageOrderIn, actor: CurrentActor, svc: Svc) -> list[ImageOut]:
        return [ImageOut.of(i) for i in svc.reorder_images(recipe_id, body.order, actor)]

    return router


def _media_router() -> APIRouter:
    router = APIRouter(prefix="/media", tags=["recipes"])

    @router.get("/{image_id}")
    def media(image_id: UUID, actor: CurrentActor, svc: Svc) -> Response:
        data, mime = svc.media(image_id, actor)
        return Response(
            data,
            media_type=mime,
            headers={
                "Content-Disposition": "inline",
                "X-Content-Type-Options": "nosniff",
                "Cache-Control": "private, max-age=31536000, immutable",  # image rows never change
            },
        )

    return router


def _tags_router() -> APIRouter:
    router = APIRouter(prefix="/tags", tags=["recipes"])

    @router.get("")
    def tags(actor: CurrentActor, svc: Svc) -> Page[TagOut]:
        return Page(items=[TagOut(name=n, count=c) for n, c in svc.tags(actor)])

    return router


def _export_router() -> APIRouter:
    router = APIRouter(prefix="/export", tags=["recipes"])

    def respond(f: Any) -> Response:
        return Response(
            f.data,
            media_type=f.media_type,
            headers={"Content-Disposition": f'attachment; filename="{f.filename}"'},
        )

    @router.get("/all")  # before /{recipe_id}
    def export_all(actor: CurrentActor, svc: Svc) -> Response:
        return respond(svc.export_all(actor))

    @router.get("/{recipe_id}")
    def export_one(
        recipe_id: UUID, actor: CurrentActor, svc: Svc, format: ExportFormat = ExportFormat.JSONLD
    ) -> Response:
        return respond(svc.export_one(recipe_id, format, actor))

    return router


def build_routers() -> list[APIRouter]:
    return [_recipes_router(), _media_router(), _tags_router(), _export_router()]
