# ADR-0023: Worker and import jobs

- Status: accepted
- Date: 2026-12-14

## Context

Spec 3.2 wants every import to be a job that keeps its source, and spec 5.6 a worker process. Stage 1 (ADR-0021) imported synchronously in the API and kept nothing. Spec 5.2 also plans a generic `JobQueue` and an outbox for `async_job` event handlers.

## Decision

- The `import_job` table of `importing` is the queue. No broker, no generic job table and no outbox: the outbox of spec 5.2 moves to the stage that first needs an `async_job` handler (likely stage 4).
- One worker process runs one job at a time. It claims the oldest queued job with one `UPDATE … RETURNING`; SQLite WAL lets it share the database with the API. Modules hand their work to the worker as `JobRunner`s (`Module.jobs()`).
- Only the worker calls models, so only it loads `pydantic_ai`, the provider SDKs and PDFium. The API checks the model specification without them and only queues.
- A job a stopped worker left running goes back to the queue at the next start, and fails after two attempts, so a file that crashes the worker cannot loop.
- Sources (link, text, photos, PDF and its rendered pages) are kept as `SourceAsset`s. Unfinished and failed jobs keep them until the user discards the job; nothing sweeps them automatically. A saved recipe keeps its sources.
- The synchronous endpoints `/import/text` and `/import/images` stay as deprecated wrappers that submit a job and wait for it (up to 120 s). The MCP link import stays synchronous and JSON-LD only.
- PDFs are read with `pypdfium2` (Apache-2.0/BSD). PyMuPDF is AGPL.

## Consequences

- A long import delays the ones queued after it. Parallel workers would need a claim that tolerates more than one process and are not planned.
- Discarded jobs delete their files; sources of saved recipes are not deleted with the recipe yet.
- The worker's heartbeat is a row in the database; the health process reports a missing or stale one as `degraded`.
- Memory budget (decided 2026-12-14): api, worker and health together may use about 450 MB instead of the 300 MB of the earlier spec 8. Measured in the container (arm64): 345 MB idle (api 145, worker 136, health 64) and 409 MB at the peak of a 10-page scanned PDF import (worker 200). Rendering at 1200 instead of 1600 px would save only about 13 MB, so the budget was raised rather than the processes optimised. Later stages are measured against 450 MB (see deployment.md, Resources).
- Amendment 2026-12-31: stages 4 to 6 needed no outbox either. `discovery_substitution` is a second table used as a queue ([ADR-0026](0026-what-can-i-cook.md)).
