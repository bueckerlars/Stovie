# Changelog

Format based on [Keep a Changelog](https://keepachangelog.com/). Versions follow [SemVer](https://semver.org/).

## [Unreleased]

## [0.5.1] - 2027-01-01

### Added

- Profile pictures: add one under Settings → "Profil", pick the round section by zooming and moving, or remove it. Logged-in users see each other's; share links do not show them.
- Monthly limit for AI requests per user: everyone sees their use under "KI-Nutzung", where the admin also sets a default and own limits. Unlimited until set.
- Settings → "Darstellung": choose light, dark or the system's mode. The choice applies to this device.

### Changed

- Login, registration, setup and password reset check the input before sending it and show the error under the field.
- Email addresses are checked more strictly: ASCII only, no apostrophes, and a domain ending in at least two letters. This also applies to logging in, so an account with another address can no longer sign in.
- "Haushalt & Konto" is now "Einstellungen": a list of sections with the open one next to it, and the list first on phones. Each section has its own address, for example `/settings/bring`.
- All page addresses are English: `/settings`, `/favorites` and `/cook`. The old ones redirect.

### Fixed

- Settings: Bring!, the import, the ingredient mapping and the export no longer show up below every tab.

## [0.5.0] - 2027-01-01

### Added

- Log in with a passkey (fingerprint, face or device PIN): "Mit Passkey anmelden" on the login page, or pick it from the suggestions of the email field. Add and remove passkeys under "Haushalt & Konto" → "Mein Konto". The password stays valid. Needs HTTPS with a domain name, or `localhost`.

### Changed

- A password reset through the admin's link also removes the account's passkeys.

## [0.4.2] - 2026-12-31

### Changed

- Bring!: flour, sugar, rice, pasta and other dry goods go to the list without an amount as long as one usual package is enough. A matching entry that is already on the list stays as it is.

### Fixed

- Bring!: the flour type is recognised in the name and in the note of an ingredient. "450 g Weizenmehl (Type 550)" now goes with "Mehl", "Type 550" on the list instead of adding a second entry.

## [0.4.1] - 2026-12-31

### Fixed

- After an upgrade behind a caching proxy such as Cloudflare, the old app kept starting and the login page reloaded endlessly. The start script now has a content hash in its name, all app files carry `Cache-Control`, and missing ones answer 404 instead of the start page.

## [0.4.0] - 2026-12-31

### Added

- Imports run in the background: the dialog closes at once and the new recipe form shows the progress, then the draft beside its original (page images, text or link; on phones under "Original"). "Offene Importe" in the "Neues Rezept" menu lists unfinished and failed imports to open, retry or discard.
- A recipe's page shows the original it was imported from.
- Import a recipe from a PDF (up to 10 pages, 15 MB). Its text goes to the model; a scanned PDF goes as page images and needs a model that reads images. The PDF and its pages are kept with the recipe.
- Import jobs: `POST /api/v1/imports` (link, text or images) answers at once with a job to poll; open, retry, discard and confirm it under `/api/v1/imports`. Failed and unfinished imports keep their source until you discard them. A saved recipe keeps its sources (`GET /api/v1/imports/sources?recipe_id=`).
- A third process, the worker, runs imports one at a time (`stovie-worker`, started by the container's supervisor). Its heartbeat shows in `/health` as `worker`; without it the status is `degraded`.
- Share links, text, photos and PDFs from other Android apps to the installed Stovie app ("Teilen" → Stovie). The new page `/import` shows what arrived and starts the import with "Importieren".
- Photo import on phones: "Seite fotografieren" opens the camera; each shot adds a page until "Laden".
- On the collection page, paste a screenshot (Ctrl+V) or drop images or a PDF anywhere to import them.
- "Haushalt & Konto" has a section "Vom Handy und Browser importieren": the bookmarklet "Zu Stovie" (imports the open page after one tap), an import-only token for the iPhone Shortcut, and how to share on Android.
- iOS: a Shortcut "Zu Stovie" sends links and photos from Safari, Photos and other apps. Build it with [docs/ios-shortcut.md](docs/ios-shortcut.md).
- Personal API tokens can carry the scope `imports:create`, which lets `POST /api/v1/imports` take `Authorization: Bearer` (for the iOS Shortcut). Tokens work on no other REST route; the admin's limit still covers only `mcp:*` scopes.
- Photo import is offered only when `MODEL_SPECIFICATION` has a model that reads images (a built-in table, overridable with `MODEL_CAPABILITIES`). Images go to those models only; without one, this is logged at start.
- "Kochen?" in the navigation: enter what you have and see which recipes fit best and what is missing. Works without AI.
- Ingredient names are suggested while you type, from a catalogue of 668 foods. Recipes link to it when saved; existing recipes are linked in the background after the upgrade.
- "Haushalt & Konto" → "Zutaten-Zuordnung" shows which food each name in your recipes stands for and lets you correct it.
- Optional decision model (`DECISION_MODEL_SPECIFICATION`): maps names the catalogue does not know and suggests substitutes for missing ingredients.
- "Mit KI erfinden" in the "Neues Rezept" menu: a new recipe from your ingredients, with cuisine, time, servings, diet and up to two purchases. Refine the draft with a wish or ask for another one before saving. Saved recipes are marked "KI-generiert". Uses `MODEL_SPECIFICATION`.
- Send a recipe's ingredients to Bring!: "Auf Einkaufsliste" on the recipe, for the servings shown, without staples unless you tick them. Amounts are added to what is already on the list. Connect your account under "Haushalt & Konto" → "Bring!". The ingredients can also be copied as text. Uses an unofficial library.

### Changed

- `APP_SECRET_KEY` now encrypts the stored Bring! passwords. After changing it, users have to connect Bring! again.

### Deprecated

- `POST /api/v1/import/text` and `/import/images`: they now wait for an import job (up to 120 s). Use `POST /api/v1/imports`.

## [0.3.0] - 2026-12-05

### Added

- Ingredients can optionally be picked per step, single lines or whole groups. A pick overrides the detection in the cook view.
- Optional AI, off unless `MODEL_SPECIFICATION` is set (Google, OpenAI, Anthropic, DeepSeek, OpenRouter, Ollama).
- Import a recipe from pasted text and review it before saving.
- Import a recipe from photos or screenshots (up to 10 pages, JPEG, PNG or WebP). Needs a model that reads images.
- Photo import reads the images first and then writes the recipe, which costs two model calls.
- AI imports are written anew as a tidy recipe with complete steps instead of copying the source. Check them before saving.
- AI imports always come with a short description and a few tags, and reuse existing tags. Missing servings and times are estimated.
- The tag field suggests existing tags while you type, instead of a dropdown.
- Tags start with a capital letter and keep one spelling. Existing tags are updated on upgrade.
- Imported ingredient lists such as "Pfeffer, Salz" become separate lines.
- Ingredient lines: "1 gr. Dose" means a large one, not a gram; an amount in brackets ("Kartoffeln (ca. 500 g)") becomes the quantity.
- The link import lets the model read pages without structured recipe data. Their text is sent to the configured provider.
- Optional Logfire tracing of model calls, without prompts or answers.

### Fixed

- Scaling keeps fractions: spoons, pieces and unitless amounts are no longer rounded.
- Cook view: a step only shows the ingredients of its own group.
- Phones: the cook view, dialogs and sheets make room for the on-screen keyboard.

## [0.2.3] - 2026-12-04

### Fixed

- The list view on phones shows tags and two lines of the description, like on wider screens.
- Cook view: going back (browser button or phone gesture) also asks first when something would be lost.

## [0.2.2] - 2026-12-03

### Changed

- Recipe cards are tidier and show more: a shortened description and the servings, in the list also more tags. A small lock replaces the "Privat" badge.

## [0.2.1] - 2026-12-03

### Added

- Finished timers open a popup that grows out of the timer, beep until stopped (30 s at most) and send a browser notification while Stovie is in the background.
- Cook view: Escape leaves it, Space goes to the next step. Leaving asks first when something would be lost.
- "Würfel" is recognised as a unit.
- Cards glide into place when sorting, and a change of servings is animated.

### Changed

- A new recipe asks before its input is discarded, also on Escape.
- The notice about rescaled quantities is gone.

### Fixed

- Long ingredient names fit in the cook view.
- Sorting by name lists A–Z above Z–A.
- 3/8 and other fifths, sixths and eighths show as fractions instead of decimals.
- Cleaner switch between grid and list with many recipes.

## [0.2.0] - 2026-12-03

### Added

- MCP server at `/mcp` (ADR-0020): personal API tokens with per-token permissions, a per-user limit set by the admin, audit of write calls. Setup in [docs/mcp.md](docs/mcp.md).

## [0.1.2] - 2026-12-03

### Added

- The selection in the sidebar and in segmented switches (e.g. grid/list) slides to the newly selected item.
- Switching between grid and list morphs the recipe cards.
- A recipe card grows into its page and shrinks back; steps in the cook view slide in with their direction; the cook view opens and closes as a circle from its button; liking a recipe makes the heart beat; Sammlung and Favoriten no longer jump while loading or switching (the Favoriten subtitle is gone); the search field stays centred.

### Changed

- Cook view: a removed timer implodes into sparks and its neighbours slide into the gap.
- Cook view: timers for times in a step start from a popup on the text (with a choice for ranges) instead of preset boxes in the timer bar; new timers fly from their popup into the bar; the own-timer button is icon only and has minus and plus buttons.
- Cook view: tidier timer popover with a clearly marked stop button.
- Cook view: a running timer shows its progress as the background of its box.

## [0.1.1] - 2026-12-03

### Added

- Cook view: own timers and a stopwatch from the timer bar.
- Redesigned cook view: ingredients of the current step first, timer bar that stays across steps, paragraphs, tap to enlarge the step image.
- Cook view timers can be adjusted by minutes before and while running; a finished timer can be extended.
- Optional image per step, shown in the cook view (also via share links), kept by history restore and duplicate, included in the ZIP export (ADR-0019, migration `f7b3d0a9c215`).

## [0.1.0] - 2026-12-02

### Added

- Project spec, architecture summary, decision records and repository basics.
- Backend skeleton (M0): platform kernel (module registry, event bus, unit of work, UUIDv7), HTTP app factory with Problem Details and security headers, SQLite persistence with Alembic, blob storage, standalone health process on port 8081, import-linter contracts.
- Frontend skeleton (M0): SvelteKit SPA, Küchentisch tokens, shadcn-svelte primitives and patterns, AppShell with feature manifests and slots, API client, PWA manifest, ESLint boundaries, Storybook, Vitest.
- Ingredients module: rule-based German/English ingredient parser, portion scaling with rounding and unit promotion, `POST /api/v1/ingredients/parse`.
- Identity module (M1): first-run setup, registration modes (open/invite/closed), invites and admin reset links, bcrypt login with rotating refresh tokens and reuse detection, CSRF double-submit, rate limits, profile and active sessions, admin users/invites/settings/audit under `/api/v1/auth`, `/me`, `/admin`.
- Recipes module: recipes with immutable versions (every edit and restore makes a new one), favourites, soft delete, duplicate, images (magic-byte check, Pillow re-encode, EXIF stripped, authenticated `/media/{id}`), tags, FTS5 search with filters and cursor paging, JSON-LD / Markdown / ZIP export, `recipes.api` for the importing module.
- Importing module (M4): link import without AI (`POST /api/v1/import/url` and `/import/save`) via recipe-scrapers (schema.org JSON-LD/Microdata), SSRF-safe fetcher (IP pinning, manual redirects, size and time limits, optional `STOVIE_IMPORTING__ALLOWED_INTERNAL_HOSTS`), image adoption, duplicate hint by URL, `recipes.import_url` capability.
- Frontend (M1 to M4): setup, login, registration and reset screens, household and account settings, recipe collection (grid/list, search, tag and time filters, favourites), recipe form with ingredient parser, groups, drag-and-drop ordering and image upload, recipe detail with portion scaling and "Frühere Fassungen", cook view (checklist, step timers, wake lock), link import, ZIP export.
- Packaging: multi-stage Dockerfile (supervisord runs API and health, non-root, read-only root FS), `compose.yaml`, installation, backup and development docs, GitHub Actions CI.
- Release pipeline: pushing a `vX.Y.Z` tag runs CI, checks that the tag matches the app versions, publishes a multi-arch image (amd64, arm64) to `ghcr.io/bueckerlars/stovie` and creates the GitHub release.
- Production image on `python:3.13-alpine` (about 205 MB on disk, 48 MB compressed, down from 380 MB), without pip, build tools and caches; supervisor lives in the app venv. `compose.yaml` pulls the published image.
- Recipe share links (ADR-0016): internal (login needed) and public (read-only for guests) links, always view-only, with random or custom slug, optional label and expiry, revoke. Management under `/api/v1/recipes/{id}/shares`, public resolve under `/api/v1/shares/{slug}` (no-index, no-referrer, no-store, per-IP rate limit), `recipes.share` capability, table `recipe_shares` (migration `478c79b3e099`).
- `GET /api/v1/recipes/{id}/versions/{version_id}`: one version with its content (owner only, 404 for non-readers, 403 `not_owner` for readers).
- Recipe detail: "Verlauf" dialog (sheet on phones) lists versions and shows a diff of an older one against the current version (changed fields old to new, ingredients and steps as +/- line diff) with a confirmed "Diese Fassung wiederherstellen".

### Changed

- Recipe detail actions are tidied: "Kochen starten" and the favourite toggle stay, "Teilen" is a menu (share link, JSON-LD and Markdown export), "Mehr" holds edit, duplicate, history and delete. The sharing feature now contributes a menu item (`recipe.detail.share`) and its dialog (`recipe.detail.overlays`) instead of a button in `recipe.detail.actions`. The "Frühere Fassungen" section is gone.

- Recipes now have an owner and a visibility (ADR-0017): `private` (default) or `public` (readable by every logged-in user). Only the owner edits, deletes, restores, changes visibility, manages images and share links; admins get no extra rights. Unreadable recipes answer 404 like missing ones, readable but foreign ones answer 403 `not_owner`. List, search, tags, media, import hint and export are scoped; the ZIP export holds only the actor's own recipes. New `PUT /api/v1/recipes/{id}/visibility`, `scope=all|mine` on the list, `visibility`, `is_owner` and `created_by_name` on recipes. Favourite and last viewed are per user. Share links lose the `permission` field (view-only). Migration `e5a2c91b7d34`.
- Recipe versions now include title, tags and source (additive migration `c3f1a7d94e20`, existing versions are backfilled), so "Wiederherstellen" also reverts those. `GET /recipes/{id}/versions` returns `title` per version; "Frühere Fassungen" shows it when it differs from the current title.

### Fixed

- The strict CSP (`default-src 'self'`) blocked the app: the SvelteKit bootstrap script is moved out of `index.html` at build time, fonts are served as files instead of `data:` URIs, the live-region style moved into the stylesheet, and `img-src` additionally allows `blob:` for upload previews.
