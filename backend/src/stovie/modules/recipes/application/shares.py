"""Share links: managed by the recipe's owner, resolved by anyone holding a valid slug. Links are view-only
(ADR-0016, ADR-0017); an internal link lets any logged-in user read even a private recipe.

Resolving never touches `last_viewed_at` and never says why a slug failed: unknown, revoked, expired and
deleted all look the same."""

from __future__ import annotations

import secrets
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import datetime
from typing import Any
from uuid import UUID

from stovie.modules.recipes.application.access import Actor, owned
from stovie.modules.recipes.application.dto import ScaledLine
from stovie.modules.recipes.application.ports import RecipesUow, UserNames
from stovie.modules.recipes.application.use_cases import RecipeService
from stovie.modules.recipes.domain.model import (
    RecipeImage,
    RecipeShare,
    RecipeView,
    ShareKind,
    clean_expiry,
    clean_label,
    clean_slug,
)
from stovie.platform.kernel.errors import ConflictError, NotFoundError, UnauthenticatedError
from stovie.platform.kernel.ids import Clock, IdGenerator
from stovie.platform.storage.blob import BlobStorage


@dataclass(frozen=True)
class ShareInfo:
    share: RecipeShare
    created_by_name: str | None
    url: str


@dataclass(frozen=True)
class SharedRecipe:
    kind: ShareKind
    view: RecipeView
    scaled: list[ScaledLine] | None
    is_owner: bool


class ShareService:
    def __init__(
        self,
        uow: Callable[[], RecipesUow],
        recipes: RecipeService,
        blobs: BlobStorage,
        names: UserNames,
        clock: Clock,
        ids: IdGenerator,
        base_url: str,
    ) -> None:
        self._uow, self._recipes, self._blobs, self._names = uow, recipes, blobs, names
        self._clock, self._ids, self._base = clock, ids, base_url.rstrip("/")

    # --- management -------------------------------------------------------------------------------

    def _infos(self, shares: list[RecipeShare]) -> list[ShareInfo]:
        names = self._names.display_names({s.created_by for s in shares})
        return [ShareInfo(s, names.get(s.created_by), f"{self._base}/s/{s.slug}") for s in shares]

    def list(self, recipe_id: UUID, actor: Actor) -> list[ShareInfo]:
        with self._uow() as uow:
            owned(uow, recipe_id, actor)
            return self._infos(uow.shares.for_recipe(recipe_id))

    def create(
        self,
        recipe_id: UUID,
        kind: ShareKind,
        slug: str | None,
        label: str | None,
        expires_at: datetime | None,
        actor: Actor,
    ) -> ShareInfo:
        now = self._clock.now()
        with self._uow() as uow:
            owned(uow, recipe_id, actor)  # first: a stranger must not learn anything from validation errors
            slug = clean_slug(slug) if slug else secrets.token_urlsafe(16)
            label, expires_at = clean_label(label), clean_expiry(expires_at, now)
            share = RecipeShare(self._ids.new_id(), recipe_id, slug, kind, label, actor.id, now, expires_at)
            if uow.shares.by_slug(slug) is not None:  # revoked slugs count: never reused
                raise ConflictError("Dieser Link-Name ist schon vergeben.", code="slug_taken")
            uow.shares.add(share)
            uow.commit()
        return self._infos([share])[0]

    def update(self, recipe_id: UUID, share_id: UUID, changes: dict[str, Any], actor: Actor) -> ShareInfo:
        """PATCH: only keys present change; kind and slug are immutable."""
        with self._uow() as uow:
            owned(uow, recipe_id, actor)
            share = uow.shares.get(recipe_id, share_id)
            if share is None or share.revoked_at is not None:
                raise NotFoundError()
            if "label" in changes:
                share = replace(share, label=clean_label(changes["label"]))
            if "expires_at" in changes:
                share = replace(share, expires_at=clean_expiry(changes["expires_at"], self._clock.now()))
            uow.shares.update(share)
            uow.commit()
        return self._infos([share])[0]

    def revoke(self, recipe_id: UUID, share_id: UUID, actor: Actor) -> None:
        with self._uow() as uow:
            owned(uow, recipe_id, actor)
            share = uow.shares.get(recipe_id, share_id)
            if share is None:
                raise NotFoundError()
            if share.revoked_at is None:  # idempotent
                uow.shares.update(replace(share, revoked_at=self._clock.now()))
                uow.commit()

    # --- resolving --------------------------------------------------------------------------------

    def _open(self, uow: RecipesUow, slug: str, logged_in: bool) -> tuple[RecipeShare, RecipeView]:
        """The link, not the recipe's visibility, grants access: an internal link opens a private recipe."""
        share = uow.shares.by_slug(slug)
        view = None if share is None else uow.recipes.get(share.recipe_id)  # None for deleted recipes
        if share is None or view is None or not share.is_active(self._clock.now()):
            raise NotFoundError()
        if share.kind is ShareKind.INTERNAL and not logged_in:
            raise UnauthenticatedError(
                "Bitte melde dich an, um dieses Rezept zu öffnen.", code="login_required"
            )
        return share, view

    def resolve(self, slug: str, actor: Actor | None, servings: int | None) -> SharedRecipe:
        with self._uow() as uow:
            share, view = self._open(uow, slug, actor is not None)
        scaled = None if servings is None else self._recipes.scaled(view, servings)
        is_owner = actor is not None and actor.id == view.recipe.created_by
        return SharedRecipe(share.kind, view, scaled, is_owner)

    def media(self, slug: str, image_id: UUID, logged_in: bool) -> tuple[bytes, str]:
        with self._uow() as uow:
            _, view = self._open(uow, slug, logged_in)
        image: RecipeImage | None = next(
            (i for i in [*view.images, *view.step_images()] if i is not None and i.id == image_id), None
        )
        if image is None:
            raise NotFoundError()
        try:
            return self._blobs.get(image.blob_path), image.mime
        except KeyError:
            raise NotFoundError() from None
