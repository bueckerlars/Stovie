# Development

Requirements: Python 3.13 with [uv](https://docs.astral.sh/uv/), Node 24.

## Run

Backend (terminal 1):

```sh
cd backend
uv sync
export APP_SECRET_KEY=$(openssl rand -hex 32) APP_ENV=dev APP_BASE_URL=http://localhost:5173
uv run python -m stovie.bootstrap.api_main      # :8000, migrates ./data on start
uv run python -m stovie.bootstrap.worker_main   # imports: link, text, photo and PDF jobs (terminal 3)
uv run python -m stovie.bootstrap.health_main   # :8081 (optional)
```

Frontend (terminal 2):

```sh
cd frontend
npm ci
npm run dev    # http://localhost:5173, proxies /api to :8000
```

Without the worker, imports stay queued. `APP_ENV=dev` turns off `Secure` cookies so plain http works. `APP_BASE_URL` must be the Vite origin, otherwise the Origin check rejects requests.

## Checks (same as CI)

```sh
cd backend && uv run pytest && uv run ruff check && uv run mypy && uv run lint-imports
cd frontend && npm run check && npm run lint && npm run test -- --run && npm run build
docker build -t stovie:dev .
```

## Releasing

Bump `version` in `backend/pyproject.toml` (and `backend/uv.lock`, via `uv lock`) and `frontend/package.json` (and `package-lock.json`), move the `[Unreleased]` entries of `CHANGELOG.md` under a new `[x.y.z] - date` heading, update the version in `compose.yaml` and `docs/installation.md`, commit, then tag and push the tag: `git tag vX.Y.Z && git push origin vX.Y.Z`. The Release workflow runs CI, fails if the tag differs from the two versions, pushes `ghcr.io/bueckerlars/stovie` (`X.Y.Z`, plus `X.Y` and `latest` unless the tag has a pre-release suffix such as `-rc.1`) for amd64 and arm64, and creates the GitHub release from the changelog section. The first publish makes the GHCR package private by default: set it to public in the package settings once.

More: [backend/README.md](../backend/README.md), [frontend/README.md](../frontend/README.md), [architecture](architecture.md).
