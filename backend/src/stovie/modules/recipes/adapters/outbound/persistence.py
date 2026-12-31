"""SQLAlchemy tables and repository for recipes. Domain objects are mapped by hand; no ORM relations."""

from __future__ import annotations

import unicodedata
from collections.abc import Collection
from dataclasses import asdict
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

import structlog
from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    TypeDecorator,
    UniqueConstraint,
    Uuid,
    and_,
    cast,
    delete,
    exists,
    func,
    literal_column,
    or_,
    select,
    update,
)
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Mapped, Session, mapped_column, sessionmaker

from stovie.modules.recipes.adapters.outbound.search import fts, match_expression
from stovie.modules.recipes.application.dto import ListItem, RecipeLines, RecipeQuery, Scope, Sort
from stovie.modules.recipes.domain.model import (
    Content,
    IngredientLine,
    Recipe,
    RecipeImage,
    RecipeShare,
    RecipeVersion,
    RecipeView,
    ShareKind,
    StepIngredients,
    Visibility,
)
from stovie.platform.kernel.errors import ConflictError, NotFoundError
from stovie.platform.kernel.events import EventBus
from stovie.platform.kernel.ids import uuid7
from stovie.platform.persistence import Base
from stovie.platform.persistence.engine import SqlAlchemyUnitOfWork

log = structlog.get_logger()


class UtcDateTime(TypeDecorator[datetime]):
    """SQLite has no time zones: store naive UTC, return aware UTC."""

    impl = DateTime
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect: Any) -> datetime | None:
        return None if value is None else value.astimezone(UTC).replace(tzinfo=None)

    def process_result_value(self, value: datetime | None, dialect: Any) -> datetime | None:
        return None if value is None else value.replace(tzinfo=UTC)


class DecimalText(TypeDecorator[Decimal]):
    """Exact decimals as text (SQLite would turn NUMERIC into floats)."""

    impl = String(32)
    cache_ok = True

    def process_bind_param(self, value: Decimal | None, dialect: Any) -> str | None:
        return None if value is None else str(value)

    def process_result_value(self, value: str | None, dialect: Any) -> Decimal | None:
        return None if value is None else Decimal(value)


class RecipeRow(Base):
    __tablename__ = "recipes"
    __table_args__ = (Index("ix_recipes_created_by_visibility", "created_by", "visibility"),)
    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    title_key: Mapped[str] = mapped_column(String(200))  # sort key: case and accents folded
    tags: Mapped[list[str]] = mapped_column(JSON)
    source_url: Mapped[str | None] = mapped_column(String(2048), nullable=True, index=True)
    source_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    origin: Mapped[str] = mapped_column(String(16))
    current_version_id: Mapped[UUID] = mapped_column(Uuid)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime)
    created_by: Mapped[UUID] = mapped_column(Uuid)  # the owner (nullable only in the database, see migration)
    visibility: Mapped[str] = mapped_column(String(16), server_default="private")  # enum as text
    deleted_at: Mapped[datetime | None] = mapped_column(UtcDateTime, nullable=True)


class RecipeUserStateRow(Base):
    """What one user keeps about a recipe they can read: favourite flag and last viewed."""

    __tablename__ = "recipe_user_state"
    recipe_id: Mapped[UUID] = mapped_column(ForeignKey("recipes.id", ondelete="CASCADE"), primary_key=True)
    user_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    is_favorite: Mapped[bool] = mapped_column(Boolean, default=False)
    last_viewed_at: Mapped[datetime | None] = mapped_column(UtcDateTime, nullable=True)


class RecipeVersionRow(Base):
    __tablename__ = "recipe_versions"
    __table_args__ = (UniqueConstraint("recipe_id", "version_no"),)
    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    recipe_id: Mapped[UUID] = mapped_column(ForeignKey("recipes.id", ondelete="CASCADE"), index=True)
    version_no: Mapped[int] = mapped_column(Integer)
    parent_version_id: Mapped[UUID | None] = mapped_column(Uuid, nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    servings: Mapped[int | None] = mapped_column(Integer, nullable=True)
    prep_min: Mapped[int | None] = mapped_column(Integer, nullable=True)
    cook_min: Mapped[int | None] = mapped_column(Integer, nullable=True)
    steps: Mapped[list[str]] = mapped_column(JSON)
    step_images: Mapped[list[str | None] | None] = mapped_column(JSON, nullable=True)
    step_ingredients: Mapped[list[dict[str, Any] | None] | None] = mapped_column(JSON, nullable=True)
    # nullable only for the expand migration; every write sets them
    title: Mapped[str | None] = mapped_column(String(200), nullable=True)
    tags: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    source_url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    source_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    change_summary: Mapped[str | None] = mapped_column(String(300), nullable=True)
    created_by: Mapped[UUID] = mapped_column(Uuid)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime)


class RecipeIngredientRow(Base):
    __tablename__ = "recipe_ingredients"
    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    version_id: Mapped[UUID] = mapped_column(ForeignKey("recipe_versions.id", ondelete="CASCADE"), index=True)
    raw_text: Mapped[str] = mapped_column(String(500))
    quantity: Mapped[Decimal | None] = mapped_column(DecimalText, nullable=True)
    quantity_max: Mapped[Decimal | None] = mapped_column(DecimalText, nullable=True)
    unit: Mapped[str | None] = mapped_column(String(32), nullable=True)
    name: Mapped[str] = mapped_column(String(200))
    note: Mapped[str | None] = mapped_column(String(300), nullable=True)
    group: Mapped[str | None] = mapped_column("group", String(100), nullable=True)
    position: Mapped[int] = mapped_column(Integer)
    ingredient_id: Mapped[UUID | None] = mapped_column(
        Uuid, nullable=True
    )  # a food of the ingredients module


class RecipeImageRow(Base):
    __tablename__ = "recipe_images"
    __table_args__ = (Index("ix_recipe_images_recipe_position", "recipe_id", "position"),)
    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    recipe_id: Mapped[UUID] = mapped_column(ForeignKey("recipes.id", ondelete="CASCADE"))
    blob_path: Mapped[str] = mapped_column(String(64))
    mime: Mapped[str] = mapped_column(String(32))
    width: Mapped[int] = mapped_column(Integer)
    height: Mapped[int] = mapped_column(Integer)
    position: Mapped[int] = mapped_column(Integer)
    is_step: Mapped[bool] = mapped_column(Boolean, server_default="0")


class RecipeShareRow(Base):
    __tablename__ = "recipe_shares"
    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    recipe_id: Mapped[UUID] = mapped_column(ForeignKey("recipes.id", ondelete="CASCADE"), index=True)
    slug: Mapped[str] = mapped_column(String(64), unique=True)
    kind: Mapped[str] = mapped_column(String(16))
    label: Mapped[str | None] = mapped_column(String(80), nullable=True)
    created_by: Mapped[UUID] = mapped_column(Uuid)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime)
    expires_at: Mapped[datetime | None] = mapped_column(UtcDateTime, nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(UtcDateTime, nullable=True)


def _title_key(title: str) -> str:
    folded = unicodedata.normalize("NFKD", title.casefold())
    return "".join(c for c in folded if not unicodedata.combining(c))


def _image(r: RecipeImageRow) -> RecipeImage:
    return RecipeImage(r.id, r.recipe_id, r.blob_path, r.mime, r.width, r.height, r.position, r.is_step)


def _line(i: RecipeIngredientRow) -> IngredientLine:
    return IngredientLine(
        i.raw_text, i.name, i.quantity, i.quantity_max, i.unit, i.note, i.group, i.ingredient_id
    )


def _version(r: RecipeVersionRow, lines: list[RecipeIngredientRow]) -> RecipeVersion:
    ingredients = tuple(_line(i) for i in sorted(lines, key=lambda x: x.position))
    content = Content(
        r.title or "", tuple(r.tags or ()), r.source_url, r.source_text, r.description, r.servings,
        r.prep_min, r.cook_min, ingredients, tuple(r.steps),
        tuple(None if i is None else UUID(i) for i in r.step_images or ()), r.note,
        tuple(None if p is None else StepIngredients(tuple(p["lines"]), tuple(p["groups"]))
              for p in r.step_ingredients or ()),
    )  # fmt: skip
    return RecipeVersion(
        r.id,
        r.recipe_id,
        r.version_no,
        r.parent_version_id,
        content,
        r.change_summary,
        r.created_by,
        r.created_at,
    )


def _recipe(r: RecipeRow, state: RecipeUserStateRow | None) -> Recipe:
    return Recipe(
        r.id, r.title, list(r.tags), r.source_url, r.source_text, r.origin,
        state is not None and state.is_favorite, r.current_version_id, r.created_at, r.created_by,
        Visibility(r.visibility), r.deleted_at, None if state is None else state.last_viewed_at,
    )  # fmt: skip


def _readable(viewer: UUID) -> Any:
    """SQL twin of `Recipe.readable_by`."""
    return or_(RecipeRow.created_by == viewer, RecipeRow.visibility == Visibility.PUBLIC)


# Sort whitelist: enum -> (key expression, descending). Never built from request text.
_EPOCH = ""  # never viewed sorts after everything viewed
_VIEWED = func.coalesce(cast(RecipeUserStateRow.last_viewed_at, String), _EPOCH)
_CREATED = cast(RecipeRow.created_at, String)
_SORTS: dict[Sort, tuple[Any, bool]] = {
    Sort.CREATED_DESC: (_CREATED, True),
    Sort.CREATED_ASC: (_CREATED, False),
    Sort.TITLE_ASC: (RecipeRow.title_key, False),
    Sort.TITLE_DESC: (RecipeRow.title_key, True),
    Sort.VIEWED_DESC: (_VIEWED, True),
    # Reverse of viewed_desc: never-viewed recipes (_EPOCH) come first, as the "least recently viewed".
    Sort.VIEWED_ASC: (_VIEWED, False),
}


class SqlRecipeRepository:
    def __init__(self, session: Session) -> None:
        self.s = session

    def _row(self, recipe_id: UUID) -> RecipeRow | None:
        return self.s.scalars(
            select(RecipeRow).where(RecipeRow.id == recipe_id, RecipeRow.deleted_at.is_(None))
        ).first()

    def add(self, view: RecipeView) -> None:
        r = view.recipe
        self.s.add(
            RecipeRow(
                id=r.id, title=r.title, title_key=_title_key(r.title), tags=r.tags, source_url=r.source_url,
                source_text=r.source_text, origin=r.origin, current_version_id=r.current_version_id,
                created_at=r.created_at, created_by=r.created_by, visibility=r.visibility,
            )
        )  # fmt: skip
        self.s.flush()
        self.add_version(view.version)

    def _state(self, recipe_id: UUID, user_id: UUID) -> RecipeUserStateRow:
        row = self.s.get(RecipeUserStateRow, (recipe_id, user_id))
        if row is None:
            row = RecipeUserStateRow(recipe_id=recipe_id, user_id=user_id, is_favorite=False)
            self.s.add(row)
        return row

    def set_favorite(self, recipe_id: UUID, user_id: UUID, favorite: bool) -> None:
        self._state(recipe_id, user_id).is_favorite = favorite

    def mark_viewed(self, recipe_id: UUID, user_id: UUID, at: datetime) -> None:
        self._state(recipe_id, user_id).last_viewed_at = at

    def get(self, recipe_id: UUID, viewer: UUID | None = None) -> RecipeView | None:
        row = self._row(recipe_id)
        if row is None:
            return None
        v = self.s.get(RecipeVersionRow, row.current_version_id)
        if v is None:  # cannot happen: versions are never deleted
            return None
        lines = list(
            self.s.scalars(select(RecipeIngredientRow).where(RecipeIngredientRow.version_id == v.id))
        )
        images = self.s.scalars(
            select(RecipeImageRow)
            .where(RecipeImageRow.recipe_id == recipe_id)
            .order_by(RecipeImageRow.position)
        )
        state = None if viewer is None else self.s.get(RecipeUserStateRow, (recipe_id, viewer))
        found = [_image(i) for i in images]
        return RecipeView(
            _recipe(row, state),
            _version(v, lines),
            [i for i in found if not i.is_step],
            step_files=[i for i in found if i.is_step],
        )

    def update_recipe(self, view: RecipeView) -> None:
        r, row = view.recipe, self._row(view.recipe.id)
        if row is None:
            raise NotFoundError()
        row.title, row.title_key, row.tags = r.title, _title_key(r.title), r.tags
        row.source_url, row.source_text = r.source_url, r.source_text
        row.current_version_id, row.visibility = r.current_version_id, r.visibility
        row.deleted_at = r.deleted_at

    def add_version(self, v: RecipeVersion) -> None:
        c = v.content
        self.s.add(
            RecipeVersionRow(
                id=v.id, recipe_id=v.recipe_id, version_no=v.version_no,
                parent_version_id=v.parent_version_id,
                description=c.description, servings=c.servings, prep_min=c.prep_min, cook_min=c.cook_min,
                steps=list(c.steps), step_images=[None if i is None else str(i) for i in c.step_images],
                step_ingredients=[None if p is None else asdict(p) for p in c.step_ingredients],
                title=c.title, tags=list(c.tags), source_url=c.source_url,
                source_text=c.source_text, note=c.note, change_summary=v.change_summary,
                created_by=v.created_by, created_at=v.created_at,
            )
        )  # fmt: skip
        self.s.flush()
        self.s.add_all(
            RecipeIngredientRow(
                id=uuid7(), version_id=v.id, raw_text=i.raw_text, quantity=i.quantity,
                quantity_max=i.quantity_max, unit=i.unit, name=i.name, note=i.note, group=i.group, position=n,
                ingredient_id=i.ingredient_id,
            )
            for n, i in enumerate(c.ingredients)
        )  # fmt: skip

    def get_version(self, recipe_id: UUID, version_id: UUID) -> RecipeVersion | None:
        v = self.s.scalars(
            select(RecipeVersionRow).where(
                RecipeVersionRow.id == version_id, RecipeVersionRow.recipe_id == recipe_id
            )
        ).first()
        if v is None:
            return None
        lines = list(
            self.s.scalars(select(RecipeIngredientRow).where(RecipeIngredientRow.version_id == v.id))
        )
        return _version(v, lines)

    def versions(self, recipe_id: UUID) -> list[RecipeVersion]:
        rows = list(
            self.s.scalars(
                select(RecipeVersionRow)
                .where(RecipeVersionRow.recipe_id == recipe_id)
                .order_by(RecipeVersionRow.version_no.desc())
            )
        )
        lines = self.s.scalars(
            select(RecipeIngredientRow).where(RecipeIngredientRow.version_id.in_([r.id for r in rows]))
        )
        by_version: dict[UUID, list[RecipeIngredientRow]] = {}
        for ln in lines:
            by_version.setdefault(ln.version_id, []).append(ln)
        return [_version(r, by_version.get(r.id, [])) for r in rows]

    def add_image(self, i: RecipeImage) -> None:
        self.s.add(
            RecipeImageRow(
                id=i.id, recipe_id=i.recipe_id, blob_path=i.blob_path, mime=i.mime, width=i.width,
                height=i.height, position=i.position, is_step=i.is_step,
            )
        )  # fmt: skip

    def delete_image(self, image_id: UUID) -> None:
        self.s.execute(delete(RecipeImageRow).where(RecipeImageRow.id == image_id))

    def save_image_order(self, images: list[RecipeImage]) -> None:
        for i in images:
            self.s.execute(
                update(RecipeImageRow).where(RecipeImageRow.id == i.id).values(position=i.position)
            )

    def get_image(self, image_id: UUID) -> RecipeImage | None:
        row = self.s.scalars(
            select(RecipeImageRow)
            .join(RecipeRow, RecipeRow.id == RecipeImageRow.recipe_id)
            .where(RecipeImageRow.id == image_id, RecipeRow.deleted_at.is_(None))
        ).first()
        return None if row is None else _image(row)

    def find_by_source_url(self, url: str, viewer: UUID) -> UUID | None:
        return self.s.scalars(
            select(RecipeRow.id)
            .where(RecipeRow.source_url == url, RecipeRow.deleted_at.is_(None), _readable(viewer))
            .order_by(RecipeRow.id)
            .limit(1)
        ).first()

    def search(
        self, query: RecipeQuery, viewer: UUID, limit: int, after: tuple[str, UUID] | None
    ) -> list[ListItem]:
        R, V, S = RecipeRow, RecipeVersionRow, RecipeUserStateRow
        key, desc = _SORTS[query.sort]
        stmt = (
            select(R, V, S.is_favorite, key.label("sort_key"))
            .join(V, V.id == R.current_version_id)
            .outerjoin(S, and_(S.recipe_id == R.id, S.user_id == viewer))
            .where(R.deleted_at.is_(None))
            .where(R.created_by == viewer if query.scope is Scope.MINE else _readable(viewer))
        )
        if query.q is not None:
            expr = match_expression(query.q)
            if expr is None:
                return []
            hits = select(fts.c.recipe_id).where(literal_column("recipe_fts").op("MATCH")(expr))
            stmt = stmt.where(R.id.in_(hits))
        for n, tag in enumerate(query.tags):
            je = func.json_each(R.tags).table_valued("value").alias(f"t{n}")
            stmt = stmt.where(exists().where(je.c.value == tag))
        if query.max_time is not None:
            total = func.coalesce(V.prep_min, 0) + func.coalesce(V.cook_min, 0)
            stmt = stmt.where(or_(V.prep_min.is_not(None), V.cook_min.is_not(None)), total <= query.max_time)
        if query.favorite is not None:
            fav = func.coalesce(S.is_favorite, False)
            stmt = stmt.where(fav == query.favorite)
        if after is not None:
            k, rid = after
            beyond = (key < k, R.id < rid) if desc else (key > k, R.id > rid)
            stmt = stmt.where(or_(beyond[0], and_(key == k, beyond[1])))
        stmt = stmt.order_by(*((key.desc(), R.id.desc()) if desc else (key.asc(), R.id.asc()))).limit(limit)
        try:
            rows = self.s.execute(stmt).all()
        except OperationalError:  # a search string FTS5 still rejects: no hits, never a 500
            log.warning("fts_query_rejected")
            return []
        covers: dict[UUID, UUID] = {}
        ids = [r.RecipeRow.id for r in rows]
        for rid, img in self.s.execute(
            select(RecipeImageRow.recipe_id, RecipeImageRow.id)
            .where(RecipeImageRow.recipe_id.in_(ids), RecipeImageRow.is_step.is_(False))
            .order_by(RecipeImageRow.position.desc())
        ):
            covers[rid] = img  # descending order, so the lowest position is written last
        return [
            ListItem(
                id=r.RecipeRow.id, title=r.RecipeRow.title, description=r.RecipeVersionRow.description,
                servings=r.RecipeVersionRow.servings, prep_min=r.RecipeVersionRow.prep_min,
                cook_min=r.RecipeVersionRow.cook_min, tags=list(r.RecipeRow.tags),
                is_favorite=bool(r.is_favorite), created_at=r.RecipeRow.created_at,
                cover_image_id=covers.get(r.RecipeRow.id), sort_key=r.sort_key,
                created_by=r.RecipeRow.created_by, visibility=Visibility(r.RecipeRow.visibility),
            )
            for r in rows
        ]  # fmt: skip

    def tag_counts(self, viewer: UUID) -> list[tuple[str, int]]:
        je = func.json_each(RecipeRow.tags).table_valued("value", joins_implicitly=True)
        count = func.count()
        rows = self.s.execute(
            select(je.c.value, count)
            .where(RecipeRow.deleted_at.is_(None), _readable(viewer))
            .group_by(je.c.value)
            .order_by(count.desc(), je.c.value)
        )
        return [(v, n) for v, n in rows]

    def owned_ids(self, owner: UUID) -> list[UUID]:
        return list(
            self.s.scalars(
                select(RecipeRow.id)
                .where(RecipeRow.deleted_at.is_(None), RecipeRow.created_by == owner)
                .order_by(RecipeRow.id)
            )
        )

    def lines_for(self, query: RecipeQuery, viewer: UUID) -> list[RecipeLines]:
        items = {i.id: i for i in self.search(query, viewer, -1, None)}  # SQLite: LIMIT -1 is no limit
        found: dict[UUID, RecipeLines] = {}
        rows = self.s.execute(
            select(RecipeRow.id, RecipeRow.current_version_id, RecipeIngredientRow)
            .join(RecipeIngredientRow, RecipeIngredientRow.version_id == RecipeRow.current_version_id)
            .where(RecipeRow.deleted_at.is_(None), _readable(viewer))
            .order_by(RecipeIngredientRow.position)
        )
        for recipe_id, version_id, row in rows:
            if recipe_id in items:
                entry = found.setdefault(recipe_id, RecipeLines(items[recipe_id], version_id, []))
                entry.lines.append(_line(row))
        return [found[i] for i in items if i in found]

    def ingredient_names(self, owner: UUID | None, *, unlinked: bool = False) -> dict[UUID, dict[str, int]]:
        stmt = (
            select(RecipeRow.created_by, RecipeIngredientRow.name, func.count())
            .join(RecipeIngredientRow, RecipeIngredientRow.version_id == RecipeRow.current_version_id)
            .where(RecipeRow.deleted_at.is_(None))
            .group_by(RecipeRow.created_by, RecipeIngredientRow.name)
        )
        if owner is not None:
            stmt = stmt.where(RecipeRow.created_by == owner)
        if unlinked:
            stmt = stmt.where(RecipeIngredientRow.ingredient_id.is_(None))
        names: dict[UUID, dict[str, int]] = {}
        for user, name, count in self.s.execute(stmt):
            names.setdefault(user, {})[name] = count
        return names

    def link_ingredients(
        self, owner: UUID, names: Collection[str], ingredient_id: UUID | None, *, unlinked: bool = False
    ) -> int:
        current = select(RecipeRow.current_version_id).where(
            RecipeRow.created_by == owner, RecipeRow.deleted_at.is_(None)
        )
        changed = 0
        for name in names:  # one by one: SQLite limits the number of bound values
            stmt = update(RecipeIngredientRow).where(
                RecipeIngredientRow.name == name, RecipeIngredientRow.version_id.in_(current)
            )
            if unlinked:
                stmt = stmt.where(RecipeIngredientRow.ingredient_id.is_(None))
            rows = self.s.execute(stmt.values(ingredient_id=ingredient_id).returning(RecipeIngredientRow.id))
            changed += len(rows.all())
        return changed


def _share(r: RecipeShareRow) -> RecipeShare:
    return RecipeShare(
        r.id, r.recipe_id, r.slug, ShareKind(r.kind), r.label,
        r.created_by, r.created_at, r.expires_at, r.revoked_at,
    )  # fmt: skip


class SqlShareRepository:
    def __init__(self, session: Session) -> None:
        self.s = session

    def add(self, share: RecipeShare) -> None:
        self.s.add(
            RecipeShareRow(
                id=share.id, recipe_id=share.recipe_id, slug=share.slug, kind=share.kind,
                label=share.label, created_by=share.created_by,
                created_at=share.created_at, expires_at=share.expires_at, revoked_at=share.revoked_at,
            )
        )  # fmt: skip
        try:
            self.s.flush()
        except IntegrityError:  # lost a race against a concurrent create with the same slug
            raise ConflictError("Dieser Link-Name ist schon vergeben.", code="slug_taken") from None

    def update(self, share: RecipeShare) -> None:
        row = self.s.get(RecipeShareRow, share.id)
        if row is None:
            raise NotFoundError()
        row.label = share.label
        row.expires_at, row.revoked_at = share.expires_at, share.revoked_at

    def get(self, recipe_id: UUID, share_id: UUID) -> RecipeShare | None:
        row = self.s.scalars(
            select(RecipeShareRow).where(RecipeShareRow.id == share_id, RecipeShareRow.recipe_id == recipe_id)
        ).first()
        return None if row is None else _share(row)

    def by_slug(self, slug: str) -> RecipeShare | None:
        row = self.s.scalars(select(RecipeShareRow).where(RecipeShareRow.slug == slug)).first()
        return None if row is None else _share(row)

    def for_recipe(self, recipe_id: UUID) -> list[RecipeShare]:
        rows = self.s.scalars(
            select(RecipeShareRow)
            .where(RecipeShareRow.recipe_id == recipe_id)
            .order_by(RecipeShareRow.created_at.desc(), RecipeShareRow.id.desc())
        )
        return [_share(r) for r in rows]


class SqlRecipesUow(SqlAlchemyUnitOfWork):
    def __init__(self, session_factory: sessionmaker[Session], bus: EventBus) -> None:
        super().__init__(session_factory, bus)
        self.recipes = SqlRecipeRepository(self.session)
        self.shares = SqlShareRepository(self.session)


class FtsIndex:
    """Keeps `recipe_fts` in step with recipes. Called by the event subscriptions (after commit)."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._sessions = session_factory

    def reindex(self, recipe_id: UUID) -> None:
        with self._sessions() as s, s.begin():
            s.execute(fts.delete().where(fts.c.recipe_id == recipe_id.hex))
            view = SqlRecipeRepository(s).get(recipe_id)
            if view is None:
                return
            c = view.version.content
            s.execute(
                fts.insert().values(
                    recipe_id=recipe_id.hex,
                    title=view.recipe.title,
                    ingredients="\n".join(
                        " ".join(p for p in (i.group, i.name, i.note) if p) for i in c.ingredients
                    ),
                    steps="\n".join(c.steps),
                    tags=" ".join(view.recipe.tags),
                )
            )

    def remove(self, recipe_id: UUID) -> None:
        with self._sessions() as s, s.begin():
            s.execute(fts.delete().where(fts.c.recipe_id == recipe_id.hex))
