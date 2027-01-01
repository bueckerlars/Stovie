# Architecture

Summary of spec sections 5 and 6. If this page and [SPEC.md](SPEC.md) disagree, the spec wins.

## Modular monolith

One deployment, split into domain modules. Each module is its own hexagon:
`domain → application → adapters`, wired by `bootstrap`. Dependencies point inward only.

```
backend/src/stovie/
├── platform/    # technical core: kernel, http, persistence, health, storage
├── modules/     # identity, ingredients, recipes, importing  (0.1.0), mcp_server (0.2.0), ai (0.3.0), discovery, shopping
│                # later: playground (0.6.0)
└── bootstrap/   # composition root
```

Folders for later modules are created with their release.

## Rules

1. A module sees only another module's `api.py` and `events.py`.
2. Import direction: `platform < identity < ingredients < recipes < importing < mcp_server < ai < discovery < playground < shopping`. Imports point left only. Older modules react to newer ones through events or extension points.
3. Each module owns its tables. Other modules store IDs only, with no ORM relations or joins across modules.
4. `platform` has no domain logic and imports no module.
5. `domain` uses the standard library only. `domain` and `application` never import `fastapi`, `sqlalchemy`, `pydantic_ai`, `httpx`, `bring_api`, `bcrypt` or `webauthn`.
6. Routers call use cases, never repositories. Authorization happens in the application layer.
7. `platform.health` imports neither `platform.http`, `modules.*` nor `fastapi`.

`import-linter` enforces the import rules in CI and prek.

## Evolution

- UUIDv7 IDs, additive migrations (expand/contract for renames and removals), enums stored as text.
- Routes live under `/api/v1/`, resource paths as in the spec sketch (ADR-0014). Only additive changes within v1; the OpenAPI schema is the contract.
- Errors are RFC 9457 Problem Details. Paging is cursor based.
- The frontend shows features only when `/api/v1/system/capabilities` reports them.
- Events are dispatched after commit. There is no outbox; background work is a worker runner over a table (ADR-0023).

## Frontend

`routes → features → patterns → ui → tokens`, never upward. Pages are built only from components.
Features never import each other; they contribute through a `manifest.ts` and named slots (spec 5.4a).

## Processes

`api` (port 8000), `worker` and `health` (port 8081) run under one supervisor in one image (spec 5.6). The worker runs the modules' `JobRunner`s (`Module.jobs()`); only it calls models ([ADR-0023](adr/0023-worker-and-import-jobs.md)).

## Tests

Domain: unit tests without mocks. Application: in-memory fakes. Adapters: one shared contract suite per port.

## Adding a feature

Follow the checklist in spec 5.2. If an existing module needs a non-additive change, open an extension point first, in its own PR.
