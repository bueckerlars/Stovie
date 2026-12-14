# ADR-0024: Capture from phone and browser

- Status: accepted
- Date: 2026-12-14

## Decision

- Android shares through the PWA's Web Share Target. The manifest posts to `/share-target`, which the service worker answers: it keeps the form in the Cache API and redirects to `/import?share=1`. The backend has no `/share-target` route.
- The bookmarklet "Zu Stovie" opens `/import?url=<page>` in a new tab. It uses the browser session, not an API token: no token sits in a bookmark, and the page never calls the API cross-origin, so there is no CORS.
- `/import` shows what arrived and starts the import only after the user taps "Importieren". Another site can link to `/import`, but cannot start model calls for the user.
- iOS gets a Shortcut "Zu Stovie" that posts links or photos to `POST /api/v1/imports` with a personal API token holding the new scope `imports:create`. It ships as a step-by-step guide ([ios-shortcut.md](../ios-shortcut.md)), not as a signed `.shortcut` file or iCloud link.
- API tokens are accepted on REST only by routes that opt in with `openapi_extra={"x-token-scope": "<scope>"}` (today only `POST /api/v1/imports`). With `Authorization: Bearer`, only the token counts: cookies are ignored and the CSRF check is skipped, and only on such a route for a token that holds the scope. A bearer request to any other route is `401`, even with a valid session cookie. This amends ADR-0020 ("not accepted by the REST API").
- The admin's per-user ceiling covers only `mcp:*` scopes. MCP refuses a token without any `mcp:*` scope.

## Context and consequences

- Spec 3.2 and 3.7 name the share target as `POST /share-target` and the bookmarklet as a token user; spec 7 names the Shortcut's target `/api/imports`. Stovie uses the service worker, the session and `/api/v1/imports` (ADR-0014) instead.
- Without an active service worker (no HTTPS, PWA not installed) Android sharing is unavailable. A just-installed PWA activates its worker at once (`skipWaiting`, `clients.claim`).
- A token import is created by the token's owner, so it appears under "Offene Importe" like any other; stage 2's limit of 20 AI imports per user and hour also caps a leaked token. Token use is recorded only as `last_used_at`.
- Pages with a strict CSP may block bookmarklets in some browsers.
- Plan: [plan-ai-stage-3.md](../plan-ai-stage-3.md).
