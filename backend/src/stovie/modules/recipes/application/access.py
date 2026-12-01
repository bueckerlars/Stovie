"""Who may do what with a recipe (ADR-0017). The only place that decides; every use case goes through it.

Not readable looks exactly like missing (404), so existence never leaks. Readable but not the owner is a
403 `not_owner`. Admins have no extra rights over recipes."""

from __future__ import annotations

from typing import Protocol
from uuid import UUID

from stovie.modules.recipes.application.ports import RecipesUow
from stovie.modules.recipes.domain.model import RecipeView
from stovie.platform.kernel.errors import ForbiddenError, NotFoundError


class Actor(Protocol):
    """What authorization needs of the caller; `identity.api.Actor` fits (application must not import it,
    that pulls in fastapi)."""

    @property
    def id(self) -> UUID: ...


def readable(uow: RecipesUow, recipe_id: UUID, actor: Actor) -> RecipeView:
    view = uow.recipes.get(recipe_id, actor.id)
    if view is None or not view.recipe.readable_by(actor.id):
        raise NotFoundError()
    return view


def owned(uow: RecipesUow, recipe_id: UUID, actor: Actor) -> RecipeView:
    view = readable(uow, recipe_id, actor)
    if view.recipe.created_by != actor.id:
        raise ForbiddenError(
            "Nur die Person, die das Rezept erstellt hat, darf das ändern.", code="not_owner"
        )
    return view
