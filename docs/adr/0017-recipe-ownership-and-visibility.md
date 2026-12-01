# ADR-0017: Recipe ownership and visibility

- Status: accepted
- Date: 2026-12-01

## Context

Until now the collection was household-shared: every logged-in user saw and edited every recipe, and being authenticated was the only authorization (SPEC 3.7, module docstring of `recipes/application/use_cases.py`). People in one instance want recipes of their own, and want to decide which ones others can see. Share links (ADR-0016) had a `Mitarbeiten` (edit) permission that only made sense in the shared model.

## Decision

- A recipe has an **owner**, `recipes.created_by` (the creator), and a `visibility` stored as text: `private` (default, owner only) or `public` (every logged-in user of the instance, read-only).
- **Only the owner changes a recipe**: update, delete, restore a version, change visibility, upload, reorder and delete images, list and manage share links, read the version history. **Admins get no extra rights over recipes**; the admin role is user management only.
- **Readers** (the owner, or anyone for a public recipe) may view, use the cook mode, scale, favourite, export it (without the owner's note), and **duplicate** it. The copy is a new private recipe owned by the actor and does not carry the owner's note.
- Favourite and "last viewed" are **per user** (table `recipe_user_state`, primary key recipe and user), no longer columns of `recipes`. The note is a versioned recipe field, so it is the owner's: other readers get `note: null`.
- Share links are **view-only**; `permission` and `SharePermission` are gone. An `internal` link lets any logged-in user read the recipe even if it is private, a `public` link anyone. The link grants access, not the recipe's visibility.
- Authorization lives in the application layer: `application/access.py` (`readable`, `owned`) is the only place that decides, and every use case receives the actor. Routers only pass it on.
- **Denial rule:** a recipe the actor may not read gives the same `404 not_found` as a missing one, so existence never leaks. A readable recipe the actor may not change gives `403` with problem code `not_owner`. Authorization is checked before payload validation so strangers learn nothing from `422`s.
- Everything that reads recipes is scoped: list and FTS search, tag list, favourites, "recently viewed", image serving (`/media/{id}`), the duplicate hint of the importer (`find_by_source_url`), and export. The ZIP export contains only the actor's **own** recipes.
- `GET /recipes` takes `scope=all` (default: own plus others' public) or `mine`. `PUT /recipes/{id}/visibility` changes visibility and creates no `RecipeVersion` (it is not content). `POST /recipes` accepts an optional `visibility`, the update payload does not.

## Consequences

- Migration `e5a2c91b7d34`: `recipes.created_by` (backfilled from version 1, nullable in the database because SQLite cannot add `NOT NULL` without rebuilding the table, which would cascade into versions and images with foreign keys on), `recipes.visibility` (text, default `private`), index `(created_by, visibility)`, new table `recipe_user_state` (existing favourites and last viewed move to the owner), drop of `recipes.is_favorite`, `recipes.last_viewed_at` and `recipe_shares.permission`. Existing recipes become private to their creator. This contracts in one step because there is no production deployment.
- Superseding ADR-0015: favourite and "last viewed" are not household-wide any more.
- Deleting a user's recipes or reassigning ownership is not covered; a deactivated user's public recipes stay readable, and nobody can edit them.
- Admins cannot repair or remove another person's recipe; a database-level fix is the only way.
- Public recipes of other people show up in the collection, search and tag counts, so tag counts differ per user.
