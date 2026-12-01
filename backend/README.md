# Stovie backend

Python 3.13, FastAPI, SQLAlchemy, managed with [uv](https://docs.astral.sh/uv/). Rules: [architecture](../docs/architecture.md).

```sh
uv sync                 # install
uv run pytest           # tests
uv run ruff check       # lint (includes S608)
uv run mypy             # types
uv run lint-imports     # architecture contracts

export APP_SECRET_KEY=$(openssl rand -hex 32) APP_ENV=dev
uv run python -m stovie.bootstrap.api_main      # API on :8000, migrates the DB on start
uv run python -m stovie.bootstrap.health_main   # health on :8081 (/health/live, /health/ready, /health)
uv run stovie-migrate revision "recipes: add tags"   # autogenerate a migration, message starts with the module
```

## Extension points for modules

- **Add a module:** create `modules/<name>/module.py` with an object satisfying `platform.kernel.module.Module`, then append it to `MODULES` in `bootstrap/modules.py`. `requires` is checked at startup (gaps and cycles fail).
- **Router:** return it from `routers()` with its own paths (`/recipes`). The platform mounts it under `/api/v1` behind `require_actor` (deny by default). Use `PublicRouter` from `platform.http.auth` for public routes. Routes are plain `def` (sync SQLAlchemy runs in FastAPI's threadpool).
- **Auth:** cookies are `__Host-session`/`__Host-refresh` (+`csrf`); with `APP_ENV=dev` they are `session`/`refresh` without `Secure` so http://localhost works. `identity.register() sets `container.dependency_overrides[require_actor] = its_dependency`. Routes needing the actor take `actor: CurrentActor` from `identity.api` (`ActorDep` in platform is untyped). `OptionalActor` (override of `optional_actor`) gives public routes the actor or None; `ClientIp` the proxy-aware address. A second override, `csrf_guard`, runs on every route.
- **Migration:** import your ORM models (on `platform.persistence.Base`) from `module.py`, run `stovie-migrate revision "<module>: message"`. All modules share `platform/persistence/migrations/versions/`.
- **Event handler:** publish with `uow.collect(MyEvent(...))` (subclass `kernel.events.Event`), react via `event_handlers()` returning `Subscription(MyEvent, handler)`. Handlers are sync, run after commit, and failures are logged only.
- **Capability:** return `{"recipes.import_url": True}` from `capabilities(settings)`; it appears in `GET /api/v1/system/capabilities`. State-dependent flags: `container.capabilities.add_provider(fn)`.
- **Ports:** `container.provide(PortProtocol, adapter)` in `register()`, `container.get(PortProtocol)` elsewhere.
