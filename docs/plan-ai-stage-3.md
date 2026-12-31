# AI stage 3: capture from the phone and the desktop

Release 0.3.x, after stage 2. See [ADR-0021](adr/0021-ai-release-stages.md), [plan-ai-stage-2.md](plan-ai-stage-2.md) and spec 3.2, 3.7, 8.1.

## Done when

- Android: "Teilen" → Stovie (installed PWA) with a link, a text or one or more images/PDFs creates an import job and opens its review.
- iOS: a Shortcut "Zu Stovie", built from `docs/ios-shortcut.md`, sends a link or photos with an `imports:create` token; the job shows up under "Offene Importe".
- The photo dialog takes several camera shots in a row; the collection page accepts dropped images/PDFs and Ctrl+V screenshots.
- The bookmarklet "Zu Stovie" opens Stovie with the current page as a link import.
- No new import endpoint: everything ends in stage 2's `POST /api/v1/imports`. Without a model, link sharing still works (JSON-LD); text and images say why they cannot.

## Design in short

- **One landing page `/import`.** Share target and bookmarklet both lead there with a payload; it asks for login if needed (`/login?next=`, existing pattern), shows the payload and an "Importieren" button, then submits through `api.importing.submit` with the normal session and CSRF header, and goes on to `/recipes/new?import=<id>` like the stage-2 dialogs.
- **Share target without a backend endpoint.** The manifest posts to `/share-target`; the existing service worker intercepts that POST, puts the `FormData` into the Cache API (`share` cache, one entry) and answers `303 /import?share=1`. The request never reaches the server, so there is no cross-site POST to protect and no cookie question.
- **Bookmarklet without a token.** `javascript:void(open('<APP_BASE_URL>/import?url='+encodeURIComponent(location.href)))`: a top-level navigation, so the `SameSite=Lax` session works and the page never calls our API cross-origin (no CORS). The GET changes nothing; the import starts with the button on `/import`.
- **Tokens on REST only where a route opts in.** `POST /imports` declares `openapi_extra={"x-token-scope": "imports:create"}`. With `Authorization: Bearer`, identity authenticates only the token (cookies ignored) and only on a route that names a scope the token holds; everywhere else a bearer request is `401`. The CSRF check is skipped only for that combination (spec 8.1: bearer requests are exempt, limited to their scope).
- **"Offene Importe" needs nothing new.** A token request yields the token owner's `Actor`; the job's `created_by` is that user, so stage 2's `GET /imports` lists it. Stage 2's limit of 20 AI jobs per user and hour also caps a leaked token.

## Steps (one commit each)

1. **Scope `imports:create` and bearer auth on opted-in routes (`identity`, `importing`).**
   - `domain/model.py`: `ApiScope.IMPORTS_CREATE`. `use_cases/tokens.py`: the admin ceiling limits only `mcp:*` scopes (`_ceiling` keeps its meaning); `create`/`set_scopes` accept `imports:create`; `authenticate` keeps `imports:create` when intersecting with the ceiling.
   - `adapters/inbound/http.py` `actor_dependency`: Bearer present → `api_tokens.authenticate`, read `request.scope["route"].openapi_extra["x-token-scope"]`, require it in the token's scopes, else `401`. `web.check_csrf`: return early for that case only. `McpAuth` is reused; `mcp_server` rejects tokens without any `mcp:*` scope.
   - `importing/adapters/inbound/http.py`: mark `POST /imports`; OpenAPI gets a bearer security scheme on it.
   - Tests: token job is listed by `GET /imports` for the owner's session; wrong scope, revoked or expired token → 401; bearer on any other route (with a valid session cookie too) → 401; CSRF still enforced on cookie requests to `POST /imports`; ceiling never strips `imports:create`; MCP refuses an imports-only token. `oasdiff` stays green (additive).
2. **Landing page and Android share target (`importing` frontend).**
   - `static/manifest.webmanifest`: `share_target` (`action: /share-target`, POST, multipart, `title`/`text`/`url`, `files` accepting `image/*` and `application/pdf`).
   - `src/service-worker.ts`: `fetch` handler for POST `/share-target` as above; `skipWaiting`/`clients.claim()` so a just-installed PWA handles the first share.
   - `features/importing/share-payload.ts`: pure `toSubmission(form | query)`: files win; else a URL from `url`, or from `text` when the rest is under 200 characters (Chrome puts links in `text`); else text. Max 10 files as in 8.1.
   - `routes/import/+page.svelte` (thin) + `features/importing/capture-landing.svelte`; route listed in the manifest's `routes`. Clears the cache entry after submit or "Abbrechen". Missing capability → German message ("Für Fotos und Text ist ein KI-Modell nötig.").
   - Tests: `share-payload` table test (Chrome, Instagram, WhatsApp shapes), landing component (login redirect, submit, missing capability).
3. **Camera pages, drop and paste (frontend).**
   - `ui/dropzone`: optional `capture` prop passed to the input. Photo dialog: second compact Dropzone "Seite fotografieren" (`capture="environment"`) shown on coarse pointers; each shot appends to the existing list, so pages add up until "Importieren".
   - `features/importing/capture-listener.svelte` in `collection.overlays`: window `paste` (image items, ignored inside inputs and editables) and window `dragover`/`drop` (images, PDF) open the photo dialog with those files via `import-state.svelte.ts`. PDFs need `ai.import_pdf`, images `ai.import_image`.
   - Tests: listener ignores paste in a textarea, drop opens the dialog with files, capture input renders.
4. **Settings section "Vom Handy und Browser importieren".**
   - `features/importing/capture-settings.svelte` in `settings.sections`: create a token with the fixed scope `imports:create` (name "iPhone", expiry 1 year preselected), show it once with a copy button, link to the Shortcut, and the bookmarklet as a draggable link built from `location.origin`.
   - `api/tokens.ts`: scope type gains `imports:create`; `mcp-panel` gets a label for it, so the token can be revoked there.
   - Tests: token created with only that scope, bookmarklet `href` encodes the page URL.
5. **iOS Shortcut, docs, release.**
   - Build "Zu Stovie" once on a Mac: accepts URLs, Safari pages and images; images → convert to JPEG, long edge 2000 px; `Get Contents of URL` POST multipart (`url` or `files`) with the bearer header; shows the job status or the Problem Detail's `detail`. Import questions ask for server URL and token.
   - No signed `.shortcut` file in this stage (owner decision): `docs/ios-shortcut.md` lists every action, step by step, so users build it themselves; the settings panel links to that guide.
   - `docs/installation.md` (PWA install for sharing, HTTPS required), spec 3.2/3.7 release notes, ADR-0024 and `docs/adr/README.md`.
   - Manual check: Android Chrome share of a link, Instagram text and 3 photos; iPhone Shortcut from Safari and Photos; bookmarklet in Firefox, Chrome, Safari (page CSP); Ctrl+V of a screenshot; a token expired mid-use.

## Spec deviations (ADR-0024, capture from phone and browser)

- `POST /share-target` is served by the service worker, not by the backend; without an active service worker sharing is unavailable.
- The bookmarklet uses the browser session, not an API token (spec 3.7 names it as a token user): no token sits in a bookmark, no CORS.
- Shared and bookmarked imports need one tap on `/import` before the job starts, so another site cannot start model calls for the user.
- Personal API tokens are accepted on REST, but only on routes that name a scope (today only `POST /api/v1/imports`); amends ADR-0020 ("not accepted by the REST API"). The admin ceiling covers only `mcp:*`.
- The Shortcut posts to `/api/v1/imports` (ADR-0014 prefix), not `/api/imports`.

## Not in this stage

Paste or drop outside the collection page, paste of links or text via Ctrl+V, share target for Firefox/desktop, offline queueing of shares, a Shortcut for text, a signed `.shortcut` file or iCloud link, a browser extension, "Zu Stovie" for logged-out users, token audit events beyond `last_used_at`, Web Push when a job is ready.
