# ADR-0015: Recipe data gaps in the 0.1.0 spec

- Status: accepted (favourite and last viewed made per user by ADR-0017)
- Date: 2026-11-30

## Decision

- **Favourite** is one household-wide flag, `Recipe.is_favorite`, as in the data model. It is not per user and not versioned.
- **"Zuletzt angesehen"** sorts by a nullable `Recipe.last_viewed_at`, set when the recipe detail is read. It is shared by the household. Recipes never viewed sort last.
- **"Eigene Notiz"** is a nullable `note` text column on `RecipeVersion`, so it is versioned with the recipe.
- **Delete** is soft (`Recipe.deleted_at`). Deleted recipes vanish from lists, search, tags, media and export. There is no trash UI and no undelete endpoint in 0.1.0.
- **Ingredient groups** ("Für den Teig") are the `group` column on `RecipeIngredient`. Order within a version is `position`; a group is a run of lines with the same `group`.

## Context and consequences

SPEC 3.1 and section 6 do not say how these features are stored. The choices keep the table list of section 6 and add only nullable columns, so they can change later with additive migrations (a per-user favourite or view table can replace the flags).

Consequences that follow from the spec's data model and are worth knowing:

- ~~`title`, `tags` and the source fields are not versioned.~~ Superseded: `title`, `tags`, `source_url` and `source_text` are versioned as well (nullable columns on `recipe_versions`, backfilled from the recipe by migration `c3f1a7d94e20`), so restoring an old version also brings back title, tags and source. The same columns on `Recipe` stay as a denormalised copy of the current version, used for lists, the `title_key` sort, duplicate-by-URL lookup and search. Every create, PATCH and restore writes the version and updates the copy in the same unit of work; nothing else writes them.
- Search and the sort key `title_key` (case and accents folded, so "Äpfel" sorts with "A") are additional columns/tables owned by `recipes`. The FTS5 index `recipe_fts` is created in the migration and maintained by subscribers to the recipe events, after commit.
