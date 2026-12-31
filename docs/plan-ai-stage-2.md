# AI stage 2: worker, import jobs, PDF, kept sources

Release 0.3.x. See [ADR-0021](adr/0021-ai-release-stages.md) and spec 3.2, 5.5, 5.6, 6, 8, 8.1.

## Done when

- Every import from the web UI (link, text, photo, PDF) is an `ImportJob`. The dialog closes at once, the UI shows the progress, and a failed or abandoned job keeps its source and can be retried.
- A PDF with a text layer goes to the model as text; a scanned PDF goes as page images, only if a vision model is configured.
- The review shows the original (page images, text or link) beside the recipe form. After saving, the recipe keeps its sources as `SourceAsset`s and shows them on its page.
- Without a vision-capable model, photo and PDF-scan import are hidden; this is logged at start.
- API, worker and health stay below about 450 MB together (spec 8, raised from 300 MB, ADR-0023), measured with a 10-page scanned PDF.

## Design in short

- **The `import_job` table is the queue.** No broker, no generic job table, no outbox yet. The worker claims the oldest `queued` row with one `UPDATE … RETURNING`, runs one job at a time and polls every second when idle. SQLite WAL already allows the second process (spec 5.6).
- **Only the worker talks to the model.** The API validates the model specification without importing `pydantic_ai` and only enqueues. That pays for most of the worker's memory: `pydantic_ai` and the provider SDKs live in one process, not two.
- Link import keeps its fast path: JSON-LD stays synchronous for MCP and `/import/url`; the UI's link dialog uses jobs like everything else.

## Steps (one commit each)

1. **Model capability table (`ai`).**
   - `adapters/outbound/capabilities.py`: regex table entry → `vision` (Gemini, GPT-4o/4.1/5, Claude 3+, Pixtral/Mistral Small/Medium 3, Llava/Qwen-VL/Gemma 3 on Ollama). Unknown models: no vision.
   - Override: `MODEL_CAPABILITIES` (JSON, `{"ollama/my-model": ["vision"]}`) in the `ai` settings.
   - Image and PDF-scan calls use a `FallbackModel` over the vision entries only. Capabilities `ai.import_text`, new `ai.import_image` and `ai.import_pdf`; `ai.import_text` no longer covers images.
   - Split `registry.py`: `check_specification()` (no `pydantic_ai` import, runs in every process) and `build_model()` (worker only). `AiModule.register` provides the extractor lazily, so the API never imports `pydantic_ai`.
   - Tests: table lookups, overrides, vision filter, "no vision" log line; `test_ai_registry.py` keeps its error messages.
2. **`ImportJob` and `SourceAsset` (`importing`).**
   - Migration `importing_create_tables`: `import_job(id, source_type, status, error, draft_json, recipe_id, created_by, created_at, updated_at, attempts, used_ai)` and `source_asset(id, import_job_id, recipe_id, kind, url, blob_path, mime, page_no)`, as spec 6 plus `attempts`, `used_ai`, `updated_at`.
   - Domain: status machine `queued → extracting → review → done | failed`, retry `failed → queued`, pure stdlib.
   - Use cases in `application/jobs.py`: `submit(source, actor)` stores the sources (text as a `text/plain` blob, images after `recipes.process_image`, URL as a row) and enqueues; `run_next()` claims and runs one job with the existing `ImportService` methods; `confirm(job_id, draft, actor)` saves the recipe, links the assets to it and marks the job `done`; `retry`, `discard`, `get`, `list_open`.
   - Rate limit from the table: at most 20 jobs with `used_ai` per user and hour, checked in `submit`. Removes the in-memory `deque` and its `shortcut:` from `LlmExtractor`.
   - Errors are stored as the German detail and `code` of the `ImportFailed`, never the model's message.
   - Tests: status machine (domain), use cases against in-memory fakes, repository contract suite (fake and SQLAlchemy).
3. **Worker process.**
   - Kernel: `Module.jobs() -> list[JobRunner]` (a named `run_next` callable that returns whether it did work); all modules return `[]` except `importing`.
   - `bootstrap/worker_main.py`: same `build(settings)`, loop over the runners, SIGTERM finishes the current job. At start, rows left in `extracting` go back to `queued`, or to `failed` after 2 attempts (a PDF that crashes the worker cannot loop).
   - Heartbeat: migration `platform_worker_heartbeat` (one row: `beat_at`, `queued`), written every 10 s. `platform.health.checks.worker_check` reads it read-only: older than 60 s → `degraded` (spec 5.6). `health_main` adds it.
   - `docker/supervisord.conf` `[program:worker]`, `pyproject` script `stovie-worker`, dev instructions in `docs/development.md`.
   - Tests: claim is exclusive with two sessions, restart recovery, heartbeat and health check.
4. **Endpoints.**
   - `POST /api/v1/imports` (multipart: `url` | `text` | `files[]`) → `202` with the job; `GET /imports` (own open jobs), `GET /imports/{id}` (status, draft, error, sources), `POST /imports/{id}/confirm`, `POST /imports/{id}/retry`, `DELETE /imports/{id}`.
   - `GET /imports/sources/{asset_id}`: owner, or anyone who may read the linked recipe (via `recipes.api`); 404 otherwise. Images inline, PDFs as `attachment`. `GET /imports/sources?recipe_id=` lists a recipe's sources.
   - `/import/text`, `/import/images` and the AI fallback of `/import/url` stay (v1 is additive only) but become wrappers: submit, wait for `review`/`failed` up to 120 s, answer in the old shape. Marked `deprecated` in OpenAPI.
   - Upload checks as in 8.1: magic bytes, 15 MB per file, 10 files, `%PDF-` allowed.
   - Tests in `test_importing_http.py`: authorisation (other user's job is 404), limits, wrappers, `oasdiff` stays green.
5. **PDF import.**
   - Dependency `pypdfium2` (Apache-2.0/BSD, musllinux wheels; check the Alpine image builds). Not PyMuPDF: AGPL.
   - `importing/adapters/outbound/pdf.py` behind a `PdfReader` port: text layer per page, render page → image (long edge 1600 px), one page at a time, then `recipes.process_image`. At most 10 pages, encrypted PDFs rejected with a German message.
   - Every page is kept as an image asset (`kind=page`, `page_no`), plus the PDF itself (`kind=pdf`). Enough text (≥ 200 characters) → text extractor; otherwise the pages go to the vision extractor; no vision model → job fails with "Für gescannte PDFs ist ein Bildmodell nötig."
   - `Origin.IMPORT_PDF`; `save`/`confirm` accept it.
   - Tests with two small fixture PDFs in `tests/fixtures/importing` (text and scanned), a page limit test, a broken PDF.
6. **Frontend.**
   - The four dialogs call `api.importing.submit`, close and open `/recipes/new?import=<id>`; that page polls `GET /imports/{id}` every 1.5 s and shows the status, then fills the form.
   - New slot `recipe.form.aside` in `recipe-form.svelte` (additive). `importing` contributes `source-panel.svelte`: page images, text or link of the job. On phones it is a tab "Original" above the form. Save goes to `confirm` when a job id is present.
   - "Offene Importe" in the `collection.create` menu: open, retry or discard.
   - `recipe.detail.aside`: "Original" with the recipe's sources.
   - PDF in the file dialog (`application/pdf`, menu entry "Aus PDF", capability `ai.import_pdf`); photo entry needs `ai.import_image`.
   - Regenerate the API client; component tests for polling, failed job and the source panel.
7. **Docs, memory, release.**
   - Measure RSS of the three processes during a 10-page scan import; record it in `docs/deployment.md`. Above 450 MB: render at lower resolution first.
   - `.env.example` (`MODEL_CAPABILITIES`), `docs/installation.md`, `docs/backup.md` (sources are in the media folder), spec 3.2/5.5/5.6 release notes, ADR-0023, ADR-0021 amendment.
   - Manual check against a real model: a text PDF, a scanned cookbook page, a handwritten card as photo, a link without JSON-LD.

## Spec deviations (ADR)

- **New ADR-0023, worker and import jobs:** `import_job` is the queue (no generic `JobQueue`, no outbox table; the outbox of spec 5.2 moves to the stage that first needs an `async_job` handler, likely stage 4). One job at a time. Unfinished and failed jobs are kept until the user discards them (no automatic sweep). Old synchronous endpoints stay as deprecated wrappers. MCP link import stays synchronous and JSON-LD only. PDF rendering with `pypdfium2`.
- **Amendment to ADR-0021:** capability table knows only `vision` (spec 5.5 also names `structured_output` and `pdf`, nothing uses them yet). Stage 2 ships without `uncertain` markers, `AIRun`, translation and unit conversion.

## Not in this stage

`uncertain` markers, `AIRun`, `llm` health check, `MODEL_VALIDATE_ONLINE`, outbox and `async_job` handlers, parallel workers, SSE/WebSocket progress (polling is enough), share target and camera capture (stage 3), bookmarklet and Ctrl+V, duplicate detection by title and ingredients, deleting sources with a recipe purge.
