# Installation

## Requirements

- Docker with Compose v2, on any host that can run a Linux container (a Raspberry Pi 4 is enough).
- A reverse proxy with TLS in front of it for anything other than `localhost`.

## Install

```sh
git clone <repo-url> stovie && cd stovie
cp .env.example .env
```

Edit `.env`:

```sh
APP_SECRET_KEY=<output of: openssl rand -hex 32>
APP_BASE_URL=https://stovie.example.com   # the public origin, exactly as typed in the browser
```

Then build and start:

```sh
docker compose up -d --build
docker compose ps        # "healthy" once the health check passes
```

Open `APP_BASE_URL`. On first run the app shows **Admin-Konto anlegen**: create the admin account there. Everything after that (registration mode, invites, users) is managed in the app.

The container runs as a non-root user with a read-only root filesystem. Database and images live in the `stovie-data` volume (`/data`). `compose.yaml` publishes the API on port 8000 and the health service on `127.0.0.1:8081` only.

## Configuration

All settings are environment variables in `.env`, see [.env.example](../.env.example). Required: `APP_SECRET_KEY` (32+ characters; the app refuses to start otherwise) and, in practice, `APP_BASE_URL`. The secret is currently only length-checked at startup and nothing is signed or encrypted with it, so changing it does not log anyone out (sessions are opaque tokens stored in the database); keep it stable anyway, later releases may use it.

## Reverse proxy

- Proxy to port 8000 and forward `Host`, `X-Forwarded-For` and `X-Forwarded-Proto`.
- `APP_BASE_URL` must equal the public origin (scheme, host, port). The app checks `Origin`/`Referer` against it, so a mismatch makes logins and edits fail with 403.
- Set `TRUSTED_PROXIES` to the proxy's address or network (comma-separated) so the real client IP is used for rate limits and the audit log. Leave it empty if the proxy is not a trusted hop.
- Send HSTS from the proxy. The app does not.
- Do not proxy port 8081. Point uptime monitors at `http://127.0.0.1:8081/health` on the host.
- Allow uploads of at least 15 MB (e.g. nginx `client_max_body_size 16m`).

## Update

```sh
git pull && docker compose up -d --build
```

Database migrations run automatically on startup. Back up first, see [backup.md](backup.md).

## Single-process mode

The image runs API and health under supervisord. To run them as separate services from the same image, use `command: api` and `command: health` with a shared `/data` volume.
