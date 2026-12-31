"""Public facade of recipes for other modules (importing). Import only this file and `events`.

recipe_id = create_recipe(RecipeDraft(title="…", ingredients=[IngredientInput(raw_text="200 g Mehl")]), actor)
add_image_from_bytes(recipe_id, image_bytes, actor)
existing = find_by_source_url(url, actor)
"""

from __future__ import annotations

from uuid import UUID

from stovie.modules.identity.api import Actor
from stovie.modules.recipes.application.dto import (
    IngredientInput,
    ListItem,
    RecipeDraft,
    RecipeLines,
    RecipeQuery,
    Scope,
)
from stovie.modules.recipes.application.shares import ShareInfo, ShareService
from stovie.modules.recipes.application.use_cases import RecipeService
from stovie.modules.recipes.domain.model import (
    IngredientLine,
    RecipeView,
    ShareKind,
    StepIngredients,
    Visibility,
    clean_tags,
)
from stovie.platform.kernel.errors import NotFoundError

# The services are for the mcp module (`container.get(...)`): each use case authorizes its actor itself.
__all__ = [
    "IngredientInput",
    "IngredientLine",
    "ListItem",
    "RecipeDraft",
    "RecipeLines",
    "RecipeQuery",
    "RecipeService",
    "RecipeView",
    "Scope",
    "ShareInfo",
    "ShareKind",
    "ShareService",
    "StepIngredients",
    "Visibility",
    "add_image_from_bytes",
    "can_read",
    "canonical_tags",
    "create_recipe",
    "find_by_source_url",
    "ingredient_index",
    "ingredient_names",
    "link_unlinked",
    "process_image",
    "relink_name",
    "tag_names",
    "unlinked_names",
]

# The module's service, set by RecipesModule.register (one app per process; the last registration wins).
_service: RecipeService | None = None


def _svc() -> RecipeService:
    if _service is None:
        raise RuntimeError("recipes module is not registered")
    return _service


def create_recipe(draft: RecipeDraft, actor: Actor) -> UUID:
    """Creates version 1 and returns the recipe id. Ingredients with only `raw_text` are parsed."""
    return _svc().create(draft, actor.id)


def add_image_from_bytes(recipe_id: UUID, data: bytes, actor: Actor) -> UUID:
    """Validates and re-encodes like an upload (15 MB, 10 per recipe). Raises ValidationFailed. Owner only."""
    return _svc().add_image(recipe_id, data, actor).id


def find_by_source_url(url: str, actor: Actor) -> UUID | None:
    """Only recipes the actor may read count."""
    return _svc().find_by_source_url(url, actor)


def can_read(recipe_id: UUID, actor: Actor) -> bool:
    """Whether the recipe exists (not deleted) and the actor may read it."""
    try:
        _svc().get(recipe_id, actor)
    except NotFoundError:
        return False
    return True


def process_image(data: bytes) -> bytes:
    """Validates and re-encodes to WebP like an upload, without storing. Raises ValidationFailed."""
    return _svc().process_image(data)


def tag_names(actor: Actor) -> list[str]:
    """Existing tags on recipes the actor may read, most used first."""
    return _svc().tag_names(actor.id)


def canonical_tags(tags: list[str], actor: Actor) -> list[str]:
    """The spelling these tags get when saved."""
    return clean_tags(tags, tag_names(actor))


def ingredient_index(query: RecipeQuery, actor: Actor) -> list[RecipeLines]:
    """The recipes the collection shows for `query`, each with its current ingredient lines."""
    return _svc().ingredient_index(query, actor)


def ingredient_names(actor: Actor) -> dict[str, int]:
    """The ingredient names in the actor's own recipes, with their number of lines."""
    return _svc().ingredient_names(actor)


def unlinked_names() -> dict[UUID, list[str]]:
    """Per user: names in their recipes without a catalogue food. Not authorized: for the worker only."""
    return _svc().unlinked_names()


def link_unlinked(owner_id: UUID) -> int:
    """Links the owner's lines whose name matches the catalogue or an alias by now. For the worker only."""
    return _svc().link_unlinked(owner_id)


def relink_name(name: str, actor: Actor) -> int:
    """Applies a changed mapping to all of the actor's lines with this name."""
    return _svc().relink_name(name, actor)
