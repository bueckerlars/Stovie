from datetime import UTC, datetime
from uuid import uuid4

import pytest

from stovie.modules.recipes.domain.model import (
    Content,
    RecipeImage,
    apply_changes,
    clean_tags,
    clean_title,
    next_version,
    reordered,
)
from stovie.platform.kernel.errors import ValidationFailed

NOW = datetime(2026, 1, 1, tzinfo=UTC)


def make(previous=None, content=None, rid=None):
    return next_version(
        previous,
        version_id=uuid4(),
        recipe_id=rid or uuid4(),
        content=content or Content(),
        change_summary=None,
        created_by=uuid4(),
        now=NOW,
    )


def test_first_version_has_no_parent():
    v = make()
    assert (v.version_no, v.parent_version_id) == (1, None)


def test_versions_chain_and_are_immutable():
    v1 = make(content=Content(servings=2))
    v2 = make(v1, apply_changes(v1.content, {"servings": 4}))
    assert (v2.version_no, v2.parent_version_id) == (2, v1.id)
    assert v1.content.servings == 2  # the old version did not change
    with pytest.raises(AttributeError):
        v1.version_no = 5  # type: ignore[misc]


def test_title_rules():
    assert clean_title("  Gulasch ") == "Gulasch"
    for bad in ("", "   ", "x" * 201):
        with pytest.raises(ValidationFailed):
            clean_title(bad)


def test_tags_are_trimmed_and_deduplicated_case_insensitively():
    assert clean_tags([" Suppe ", "suppe", "", "Schnell  und  einfach"]) == ["Suppe", "Schnell und einfach"]


def test_reordered_needs_every_image_once():
    rid = uuid4()
    imgs = [RecipeImage(uuid4(), rid, "k", "image/webp", 1, 1, n) for n in range(3)]
    out = reordered(imgs, [imgs[2].id, imgs[0].id, imgs[1].id])
    assert [(i.id, i.position) for i in out] == [(imgs[2].id, 0), (imgs[0].id, 1), (imgs[1].id, 2)]
    for bad in ([imgs[0].id], [imgs[0].id, imgs[0].id, imgs[1].id], [*[i.id for i in imgs], uuid4()]):
        with pytest.raises(ValidationFailed):
            reordered(imgs, bad)
