# Deployment

Operator reference for running Stovie in production. For the first install in five minutes see [installation.md](installation.md); backups in detail are in [backup.md](backup.md).

## Image

`ghcr.io/bueckerlars/stovie`, multi-arch (`linux/amd64`, `linux/arm64`, so a Raspberry Pi 4 on a 64-bit OS works). About 48 MB to pull, 205 MB on disk ([ADR-0018](adr/0018-container-base-image.md)).

| Tag | Meaning |
| --- | --- |
| `0.4.1` | exactly this release, never changes |
| `0.4` | latest patch of the minor, for hands-off bugfixes |
| `latest` | latest stable release (pre-releases like `0.2.0-rc.1` only get their exact tag) |

Pin the exact version in production and update on purpose. Releases are built from tags by the Release workflow and carry provenance and SBOM attestations.

## Compose

`compose.yaml` in the repository is the reference. The parts that matter:

```yaml
services:
  stovie:
    image: ghcr.io/bueckerlars/stovie:0.4.1
    restart: unless-stopped
    env_file: .env
    ports:
      - "${STOVIE_PORT:-8000}:8000"
      - "127.0.0.1:${STOVIE_HEALTH_PORT:-8081}:8081"   # health: never public
    volumes:
      - stovie-data:/data
    read_only: true
    tmpfs: [/tmp]
    security_opt: ["no-new-privileges:true"]
    cap_drop: [ALL]
volumes:
  stovie-data:
```

With a reverse proxy on the same host, publish the API on loopback only (`127.0.0.1:8000:8000`) so that the proxy is the only way in.

## Configuration

Environment variables, usually in `.env` (template: [.env.example](../.env.example)).

| Variable | Default | Meaning |
| --- | --- | --- |
| `APP_SECRET_KEY` | none, **required** | 32+ characters (`openssl rand -hex 32`); the app refuses to start otherwise. Encrypts the stored Bring! passwords; after a change users connect Bring! again. |
| `APP_BASE_URL` | `http://localhost:8000` | The public origin exactly as typed in the browser: scheme, host and port if not default, no path. Every state-changing request is checked: its `Origin` (or `Referer`) must equal this origin, otherwise 403. Invite and password-reset links are built from it. |
| `APP_ENV` | `prod` | `prod` or `dev`. **Never `dev` in production**: `dev` drops the `Secure` flag and the `__Host-` prefix of the session and refresh cookies and switches logs to console format. In `prod` the cookies are `Secure`, so the site must be served over HTTPS (browsers accept them on `http://localhost` only). |
| `TRUSTED_PROXIES` | empty | Comma-separated addresses or networks of reverse proxies. Only then is `X-Forwarded-For` used for the client IP (rate limits, audit log, sessions list). Empty means the direct peer is the client. |
| `STOVIE_MODULES__DISABLED` | empty | Comma-separated module names to switch off. |
| `STOVIE_IMPORTING__ALLOWED_INTERNAL_HOSTS` | empty | Hosts the link import may fetch although they resolve to private addresses. Everything else private stays blocked. |
| `MODEL_SPECIFICATION` | empty | JSON list of `provider/model` entries, first is primary, the rest are fallbacks. Empty: no AI. A bad entry stops the start with a message. See [installation.md](installation.md#ai-optional). |
| `DECISION_MODEL_SPECIFICATION` | empty | Same format, providers `google`, `openai` and `typesafe`. Maps unknown ingredient names and finds substitutes. Empty: catalogue only. |
| `PROVIDER_API_KEY__<PROVIDER>` | empty | API key per provider named in the list. |
| `PROVIDER_BASE_URL__<PROVIDER>` | empty | Other endpoint (proxy); required for `ollama`. |
| `LOGFIRE_TOKEN` | empty | Sends model call traces (tokens, cost, user id, no prompts or answers) to Pydantic Logfire. |
| `APP_DATA_DIR` | `/data` (image) | Where the database and media live. |
| `APP_HOST`, `APP_PORT` | `0.0.0.0`, `8000` (image) | API listen address. |
| `HEALTH_HOST`, `HEALTH_PORT` | `0.0.0.0`, `8081` (image) | Health service listen address. |
| `STOVIE_PORT`, `STOVIE_HEALTH_PORT` | `8000`, `8081` | Only used by `compose.yaml`: host ports. |

## HTTPS and reverse proxy

Terminate TLS in front of the container; the app itself speaks plain HTTP and does not send HSTS (set it at the proxy). The app uses no WebSockets, so no upgrade handling is needed.

- Forward `Host` and `X-Forwarded-For`. The app reads only `X-Forwarded-For` (`X-Forwarded-Proto` is not used; the cookie flags depend on `APP_ENV`).
- `TRUSTED_PROXIES` must contain the proxy as the container sees it. With a proxy on the Docker host that is the bridge gateway (often `172.16.0.0/12`, check `docker network inspect`); with a proxy container, its network. The rightmost untrusted `X-Forwarded-For` hop is taken as the client. A too wide value lets clients spoof their address, an empty one makes every rate limit count the proxy as one client.
- Allow request bodies of at least 16 MB: images up to 15 MB are accepted (`MAX_IMAGE_BYTES`), a proxy limit below that rejects uploads before the app can answer. The ZIP export is a download, no limit needed.
- Do not proxy port 8081.

Caddy:

```
stovie.example.com {
    request_body { max_size 16MB }
    reverse_proxy 127.0.0.1:8000
}
```

(Caddy sets `X-Forwarded-For` itself; add `TRUSTED_PROXIES=172.16.0.0/12` or whatever address Caddy appears from.)

nginx:

```nginx
server {
    listen 443 ssl;
    server_name stovie.example.com;
    client_max_body_size 16m;
    add_header Strict-Transport-Security "max-age=31536000" always;
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

## Hardening already in the image

- Runs as uid 10001 (`stovie`), never root; no shell tooling beyond BusyBox, no pip, no compilers.
- Works with `read_only: true`; the only writable places are `/data` (volume) and `/tmp` (tmpfs). Bytecode is precompiled, so a read-only root does not slow the start.
- Compose drops all capabilities and sets `no-new-privileges`.
- The health service is a separate process on 8081 and should only be reachable from the host or an internal network.
- The API sets a strict `Content-Security-Policy` (`default-src 'self'`, `frame-ancestors 'none'`), `X-Content-Type-Options: nosniff` and `Referrer-Policy: same-origin`. Cookies are `HttpOnly` (session, refresh), `SameSite` and, in `prod`, `Secure` with the `__Host-` prefix; state-changing requests also need the CSRF header.
- Uploaded images are re-encoded (EXIF removed) and served only to authorized users.

## Data and persistence

Everything is in `/data`: `stovie.db` (SQLite, WAL mode, with `stovie.db-wal` and `stovie.db-shm` while running) and `media/` (images). A named volume works out of the box. For a **bind mount** the directory must be writable by uid 10001: `sudo chown 10001 ./data`.

Backups and restore, including the online `sqlite3 .backup` variant and why a plain `cp` is not safe, are in [backup.md](backup.md). The in-app ZIP export is per user (own recipes only, no users or history); it is no substitute for a volume backup.

## Upgrades

1. Read the [CHANGELOG](../CHANGELOG.md).
2. Back up (see above).
3. Change the tag in `compose.yaml`, then `docker compose pull && docker compose up -d`.

Database migrations run automatically on startup. There are no down migrations: to go back to an older version, restore the backup taken in step 2. Run one instance only (see limits).

## Health and monitoring

The health service on port 8081 answers from a cache and does not touch the API request path:

- `GET /health/live`: the process is up, always 200.
- `GET /health/ready`: 200 unless the status is `down`, then 503 (after 3 consecutive failed checks). This is the Docker `HEALTHCHECK`.
- `GET /health`: full JSON with version, uptime and the components `api` (internal ping), `database` (connection and migration at head) and `storage` (free space).

Point uptime monitors at `http://127.0.0.1:8081/health` on the host. `docker compose ps` shows `healthy` once ready.

## Logging

All processes log to stdout/stderr, captured by Docker (`docker compose logs -f stovie`): API and worker in structured JSON (`APP_ENV=prod`) with sensitive values masked, supervisord and the health process as plain lines. Configure log rotation in the Docker daemon (`log-driver` options `max-size`, `max-file`) on small disks.

## Resources

A Raspberry Pi 4 (2 GB or more) is sufficient for a household. Three processes run: API, worker (imports, one at a time) and health. The database, images and kept import sources (photos, PDFs and their pages) are the only real disk consumers, so plan for the number of photos.

Measured on 2026-12-14 (image `stovie:dev`, arm64, RSS per process) during the import of a 10-page scanned PDF with a Gemini model:

| Process | Idle | Peak during the import |
| --- | --- | --- |
| api | 145 MB | 145 MB |
| worker | 136 MB | 200 MB (loads the model SDK and PDFium on its first job) |
| health | 64 MB | 64 MB |
| **total** | **345 MB** | **409 MB** |

This is within the budget of about 450 MB for the three processes together (spec 8, raised from 300 MB, [ADR-0023](adr/0023-worker-and-import-jobs.md)). Rendering the pages at 1200 instead of 1600 px would save only about 13 MB; the idle size of the three processes is what counts.

## First start

Open the public URL: **Admin-Konto anlegen** creates the first (admin) account. Afterwards, in the app settings, choose the registration mode: `open` (anyone may register), `invite` (default, by invite link) or `closed`. Invites and password resets are links created by the admin; they use `APP_BASE_URL`. Admins manage users but have no access to other people's private recipes ([ADR-0017](adr/0017-recipe-ownership-and-visibility.md)).

## Known limits

- **One instance only.** SQLite with local files; do not run several API containers on one volume or scale horizontally. API, worker and health may run as separate services from the same image on the same host ([installation.md](installation.md#single-process-mode)).
- **One worker.** Imports run one at a time; a queued import waits for the one before it. Unfinished and failed imports keep their source until the user discards them under "Offene Importe"; nothing deletes them automatically.
- The guest rate limit of public share links (120 requests per 15 minutes and address) is in memory and resets on restart.
- Link import needs outbound internet access from the container and refuses private, loopback and link-local addresses (SSRF protection); fetches time out after 10 s and are limited to 5 MB of HTML. Use `STOVIE_IMPORTING__ALLOWED_INTERNAL_HOSTS` for a deliberate exception.
- Bring! needs outbound access to `api.getbring.com`. Stovie uses an unofficial library for it, which can break when Bring! changes its API. Switch the feature off with `STOVIE_MODULES__DISABLED=shopping`.
- No built-in TLS, HSTS, backups or email: password resets and invites are links the admin hands over.

## Go-live checklist

- [ ] `APP_SECRET_KEY` is random, 32+ characters, stored safely.
- [ ] `APP_BASE_URL` equals the public origin including `https://`; `APP_ENV` is not `dev`.
- [ ] HTTPS works, HSTS is set at the proxy, upload limit is at least 16 MB.
- [ ] `TRUSTED_PROXIES` matches the proxy; client IPs in the admin audit log are real.
- [ ] Port 8081 is not reachable from outside; port 8000 only through the proxy if possible.
- [ ] Image tag is pinned to an exact version.
- [ ] Admin account created, registration mode chosen.
- [ ] A backup was taken and a restore was tried once.
- [ ] Uptime monitor points at `/health`; Docker log rotation is configured.
