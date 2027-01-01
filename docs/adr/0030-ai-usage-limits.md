# ADR-0030: Monthly AI limit per user

- Status: accepted
- Date: 2027-01-01

## Decision

- The admin limits how many requests to a model each user may make per calendar month (UTC): a default for everyone, and per user an own number, unlimited or 0 (blocked). Without settings everything is unlimited.
- A request is one import, generation, refinement or retry that reaches a model, including those sent with an API token. It counts when it is queued (a link: right before the model reads the page), whether or not it succeeds. A restart after a worker crash does not count again.
- Substitute suggestions and the ingredient mapping run in the background and do not count.
- The limit of 20 requests per hour stays, also for unlimited users.
- `importing` owns it (`import_ai_limit`, `import_ai_use`), where the requests are already counted. The UI, own usage and the admin's limits, is the settings section "KI-Nutzung" in `account`.

## Context and consequences

- Counting requests, not tokens or money: users understand it and no price table is needed. Costs stay visible in Logfire. A long PDF costs more than a short text but counts the same.
- A file that turns out to need a model that is not configured (a scanned PDF without a vision model) is counted although no model is called: that only shows in the worker.
- A queued job still runs if the limit is lowered afterwards.
- Usage before this change is not counted, except that of the last hour.
- A new model feature must call `use_ai` to fall under the limit.
