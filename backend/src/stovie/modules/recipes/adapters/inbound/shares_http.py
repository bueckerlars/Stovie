"""Share-link routes: management under /recipes/{id}/shares (owner), resolving under /shares (public)."""

from __future__ import annotations

import time
from collections import defaultdict, deque
from collections.abc import Callable, Coroutine
from datetime import datetime
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute
from pydantic import BaseModel, ConfigDict, Field

from stovie.modules.identity.api import Actor, ClientIp, CurrentActor, OptionalActor
from stovie.modules.recipes.adapters.inbound.http import IngredientOut, ScaledOut
from stovie.modules.recipes.application.shares import SharedRecipe, ShareInfo, ShareService
from stovie.modules.recipes.domain.model import RecipeImage, ShareKind, StepIngredients
from stovie.platform.http.app import API_PREFIX, get_container
from stovie.platform.http.auth import PublicRouter
from stovie.platform.kernel.container import Container
from stovie.platform.kernel.errors import RateLimitedError, StovieError


def _service(c: Annotated[Container, Depends(get_container)]) -> ShareService:
    return c.get(ShareService)


Svc = Annotated[ShareService, Depends(_service)]


class Req(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ShareIn(Req):
    kind: ShareKind
    slug: str | None = Field(None, max_length=200)  # validated in the domain (slug_invalid)
    label: str | None = Field(None, max_length=200)
    expires_at: datetime | None = None


class SharePatchIn(Req):
    label: str | None = Field(None, max_length=200)
    expires_at: datetime | None = None


class ShareOut(BaseModel):
    id: UUID
    recipe_id: UUID
    slug: str
    kind: ShareKind
    label: str | None
    url: str
    created_at: datetime
    created_by_name: str | None
    expires_at: datetime | None
    revoked_at: datetime | None

    @classmethod
    def of(cls, i: ShareInfo) -> ShareOut:
        s = i.share
        return cls(
            id=s.id, recipe_id=s.recipe_id, slug=s.slug, kind=s.kind, label=s.label,
            url=i.url, created_at=s.created_at, created_by_name=i.created_by_name, expires_at=s.expires_at,
            revoked_at=s.revoked_at,
        )  # fmt: skip


class SharesOut(BaseModel):
    items: list[ShareOut]


class SharedImageOut(BaseModel):
    id: UUID
    url: str
    width: int
    height: int


class SharedRecipeBody(BaseModel):
    id: UUID | None  # only for logged-in viewers
    title: str
    description: str | None
    servings: int | None
    prep_min: int | None
    cook_min: int | None
    ingredients: list[IngredientOut]
    scaled_ingredients: list[ScaledOut] | None
    steps: list[str]
    step_images: list[SharedImageOut | None]  # one per step
    step_ingredients: list[StepIngredients | None]  # one per step, None = automatic
    tags: list[str]
    source_url: str | None
    source_text: str | None
    note: str | None  # the owner's private note: only the owner sees it
    images: list[SharedImageOut]


class SharedOut(BaseModel):
    kind: ShareKind
    logged_in: bool
    recipe: SharedRecipeBody

    @classmethod
    def of(cls, s: SharedRecipe, slug: str, logged_in: bool) -> SharedOut:
        r, c = s.view.recipe, s.view.version.content

        def image(i: RecipeImage) -> SharedImageOut:
            url = f"{API_PREFIX}/shares/{slug}/media/{i.id}"
            return SharedImageOut(id=i.id, url=url, width=i.width, height=i.height)

        body = SharedRecipeBody(
            id=r.id if logged_in else None, title=r.title, description=c.description, servings=c.servings,
            prep_min=c.prep_min, cook_min=c.cook_min,
            ingredients=[IngredientOut.of(i) for i in c.ingredients],
            scaled_ingredients=None if s.scaled is None else [ScaledOut.of(x) for x in s.scaled],
            step_ingredients=list(c.step_ingredients) or [None] * len(c.steps),
            steps=list(c.steps), tags=r.tags, source_url=r.source_url, source_text=r.source_text,
            note=c.note if s.is_owner else None,
            images=[image(i) for i in s.view.images],
            step_images=[None if i is None else image(i) for i in s.view.step_images()],
        )  # fmt: skip
        return cls(kind=s.kind, logged_in=logged_in, recipe=body)


# --- public side --------------------------------------------------------------------------------------

_NO_INDEX = {
    "X-Robots-Tag": "noindex, nofollow",
    "Referrer-Policy": "no-referrer",
    "Cache-Control": "private, no-store",
}
GUEST_LIMIT, GUEST_WINDOW = 120, 15 * 60  # requests per client address and seconds


class GuestLimiter:
    """shortcut: in-memory sliding window per process, forgotten on restart; fine for one api process,
    move to a shared store if the api ever runs with several workers."""

    def __init__(self, limit: int = GUEST_LIMIT, window: float = GUEST_WINDOW) -> None:
        self.limit, self.window = limit, window
        self._hits: defaultdict[str, deque[float]] = defaultdict(deque)

    def hit(self, key: str) -> None:
        now, q = time.monotonic(), self._hits[key]
        while q and q[0] <= now - self.window:
            q.popleft()
        if len(q) >= self.limit:
            raise RateLimitedError("Zu viele Anfragen. Bitte versuche es später erneut.")
        q.append(now)
        if len(self._hits) > 10_000:  # drop idle addresses
            for k in [k for k, v in self._hits.items() if not v or v[-1] <= now - self.window]:
                del self._hits[k]


class SharedRoute(APIRoute):
    """Adds the no-index and no-referrer headers to every answer, errors included."""

    def get_route_handler(self) -> Callable[[Request], Coroutine[Any, Any, Response]]:
        inner = super().get_route_handler()

        async def handler(request: Request) -> Response:
            try:
                resp = await inner(request)
            except (StovieError, RequestValidationError) as exc:
                handlers = request.app.exception_handlers
                handle = next(h for c in type(exc).__mro__ if (h := handlers.get(c)))
                resp = await handle(request, exc)
            resp.headers.update(_NO_INDEX)
            return resp

        return handler


def _guard(request: Request, actor: OptionalActor, ip: ClientIp) -> Actor | None:
    """The member, or None for a guest; guests are rate limited per client address (one limiter per app)."""
    if actor is None:
        state = request.app.state
        if getattr(state, "guest_limiter", None) is None:
            state.guest_limiter = GuestLimiter()
        state.guest_limiter.hit(ip)
    return actor


Viewer = Annotated[Actor | None, Depends(_guard)]


def _public_router() -> APIRouter:
    router = PublicRouter(prefix="/shares", tags=["shares"], route_class=SharedRoute)

    @router.get("/{slug}")
    def resolve(
        slug: str, svc: Svc, viewer: Viewer, servings: Annotated[int | None, Query(ge=1, le=1000)] = None
    ) -> SharedOut:
        return SharedOut.of(svc.resolve(slug, viewer, servings), slug, viewer is not None)

    @router.get("/{slug}/media/{image_id}")
    def media(slug: str, image_id: UUID, svc: Svc, viewer: Viewer) -> Response:
        data, mime = svc.media(slug, image_id, viewer is not None)
        return Response(data, media_type=mime, headers={"Content-Disposition": "inline"})

    return router


# --- management ---------------------------------------------------------------------------------------


def _manage_router() -> APIRouter:
    router = APIRouter(prefix="/recipes/{recipe_id}/shares", tags=["shares"])

    @router.get("")
    def list_shares(recipe_id: UUID, actor: CurrentActor, svc: Svc) -> SharesOut:
        return SharesOut(items=[ShareOut.of(i) for i in svc.list(recipe_id, actor)])

    @router.post("", status_code=201)
    def create(recipe_id: UUID, body: ShareIn, actor: CurrentActor, svc: Svc) -> ShareOut:
        return ShareOut.of(svc.create(recipe_id, body.kind, body.slug, body.label, body.expires_at, actor))

    @router.patch("/{share_id}")
    def patch(recipe_id: UUID, share_id: UUID, body: SharePatchIn, actor: CurrentActor, svc: Svc) -> ShareOut:
        return ShareOut.of(svc.update(recipe_id, share_id, body.model_dump(exclude_unset=True), actor))

    @router.delete("/{share_id}", status_code=204)
    def revoke(recipe_id: UUID, share_id: UUID, actor: CurrentActor, svc: Svc) -> Response:
        svc.revoke(recipe_id, share_id, actor)
        return Response(status_code=204)

    return router


def build_share_routers() -> list[APIRouter]:
    return [_manage_router(), _public_router()]
