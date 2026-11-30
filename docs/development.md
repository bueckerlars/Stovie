# Development

Requirements: Python 3.13 with [uv](https://docs.astral.sh/uv/), Node 24.

## Run

Backend (terminal 1):

```sh
cd backend
uv sync
export APP_SECRET_KEY=$(openssl rand -hex 32) APP_ENV=dev APP_BASE_URL=http://localhost:5173
uv run python -m stovie.bootstrap.api_main      # :8000, migrates ./data on start
uv run python -m stovie.bootstrap.health_main   # :8081 (optional)
```

Frontend (terminal 2):

```sh
cd frontend
npm ci
npm run dev    # http://localhost:5173, proxies /api to :8000
```

`APP_ENV=dev` turns off `Secure` cookies so plain http works. `APP_BASE_URL` must be the Vite origin, otherwise the Origin check rejects requests.

## Checks (same as CI)

```sh
cd backend && uv run pytest && uv run ruff check && uv run mypy && uv run lint-imports
cd frontend && npm run check && npm run lint && npm run test -- --run && npm run build
docker build -t stovie:dev .
```

More: [backend/README.md](../backend/README.md), [frontend/README.md](../frontend/README.md), [architecture](architecture.md).
