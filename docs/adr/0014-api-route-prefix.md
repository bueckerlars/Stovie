# ADR-0014: API route prefix

- Status: accepted
- Date: 2026-11-30

## Decision

All HTTP routes live under `/api/v1/`. The resource paths from spec section 7 stay as they are below it (`/api/v1/recipes`, `/api/v1/auth/login`, `/api/v1/me`, `/api/v1/admin/...`, `/api/v1/import/url`, `/api/v1/ingredients/parse`, `/api/v1/media/{id}`, `/api/v1/export/...`, `/api/v1/system/capabilities`). A module's routers declare their own paths and the platform mounts all of them under `/api/v1`.

## Context and consequences

Spec 5.2 said `/api/v1/<module>/...` while the spec sketch in section 7 said `/api/...`. Resource paths are not forced to start with the module name, so `identity` can serve `/auth`, `/me` and `/admin` and `importing` can serve `/import`. Public routes (login, capabilities) are marked explicitly, everything else requires an actor. `/internal/ping` and the health endpoints stay outside `/api`.
