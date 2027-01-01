# Installation

Quick first install. For production details (proxy, hardening, monitoring, upgrades, checklist) see [deployment.md](deployment.md).

## Requirements

- Docker with Compose v2, on any host that can run a Linux container (a Raspberry Pi 4 is enough).
- A reverse proxy with TLS in front of it for anything other than `localhost`.

## Install

```sh
mkdir stovie && cd stovie
curl -fsSLO https://raw.githubusercontent.com/bueckerlars/Stovie/main/compose.yaml
curl -fsSL https://raw.githubusercontent.com/bueckerlars/Stovie/main/.env.example -o .env
```

(Or clone the repository and use its `compose.yaml` and `.env.example`.)

Edit `.env`:

```sh
APP_SECRET_KEY=<output of: openssl rand -hex 32>
APP_BASE_URL=https://stovie.example.com   # the public origin, exactly as typed in the browser
```

Then start it. The image `ghcr.io/bueckerlars/stovie` is published for `linux/amd64` and `linux/arm64` (Raspberry Pi 4 and newer). Tags: `0.5.0` (exact), `0.5` (latest patch of that minor) and `latest` (latest stable release). `compose.yaml` pins the exact version.

```sh
docker compose up -d
docker compose ps        # "healthy" once the health check passes
```

### Build it yourself

Clone the repository, uncomment `build: .` in `compose.yaml` and run `docker compose up -d --build`. The build needs no tools besides Docker.

Open `APP_BASE_URL`. On first run the app shows **Admin-Konto anlegen**: create the admin account there. Everything after that (registration mode, invites, users) is managed in the app.

The container runs as a non-root user with a read-only root filesystem. Database and images live in the `stovie-data` volume (`/data`). `compose.yaml` publishes the API on port 8000 and the health service on `127.0.0.1:8081` only.

## Configuration

All settings are environment variables in `.env`, see [.env.example](../.env.example). Required: `APP_SECRET_KEY` (32+ characters; the app refuses to start otherwise) and, in practice, `APP_BASE_URL`. The secret encrypts the users' Bring! passwords in the database. Keep it stable: after a change everyone has to connect Bring! again. It does not log anyone out (sessions are opaque tokens stored in the database).

## AI (optional)

Without configuration Stovie makes no AI calls. To import recipes from pasted text, photos or screenshots, PDFs, and from links whose page has no structured recipe data, and to have recipes invented from what you have at home, set a model and its key in `.env`, then `docker compose up -d`:

```sh
MODEL_SPECIFICATION=["<provider>/<model>"]
PROVIDER_API_KEY__<PROVIDER>=...
```

Providers: `google`, `openai`, `anthropic`, `deepseek`, `openrouter`, and `ollama` (set `PROVIDER_BASE_URL__OLLAMA`, no key). Model names are only checked on first use. Photo import and scanned PDFs need a model that reads images: a built-in table knows Gemini, GPT-4o/4.1/5, Claude 3 and later, Pixtral, Mistral Small/Medium and Llava, Qwen-VL and Gemma 3. Photo import is hidden without one, and the start log says so (`ai_no_vision_model`). For a model the table does not know, set `MODEL_CAPABILITIES={"ollama/my-model": ["vision"]}` (or `[]` to turn vision off).

What leaves your server: the pasted text, the uploaded images (re-encoded, without EXIF data), the text or the pages of a PDF, or the visible text of such a page, goes to the configured provider. Imports run in the worker process; the originals are kept with the recipe. This costs money with cloud providers; each user is limited to 20 AI imports and generated recipes per hour.

For a generated recipe, what you enter in the dialog, the names of your tags and, when refining, the draft go to the provider. The model may ignore a limit such as "Nur Vorhandenes" or a diet: check the recipe, especially with allergies.

### Decision model

"Was kann ich kochen?" works without AI: Stovie knows about 630 foods. A decision model can map names it does not know and suggest substitutes for missing ingredients:

```sh
DECISION_MODEL_SPECIFICATION=["google/<model>"]
```

Providers: `google`, `openai` and `typesafe`, with the same `PROVIDER_API_KEY__<PROVIDER>` variables. It needs a model with a decisions endpoint, so Ollama does not work. We have not measured the accuracy of any model yet and recommend none. Check its mappings under "Haushalt & Konto" → "Zutaten-Zuordnung".

What leaves your server: for mapping, only the unknown ingredient names, in the background and at most 10 per minute. For substitutes, the ingredients you typed and the titles and ingredient lines of the best hits, including public recipes of other users. Each user is limited to 30 such searches per hour.

## Import from phone and browser

Under **Haushalt & Konto → Vom Handy und Browser importieren** each user finds:

- **Android:** install Stovie as an app (Chrome menu → **App installieren**). It then appears in the share menu for links, text, photos and PDFs. This needs HTTPS (or `localhost`): without it the browser offers no install and no service worker.
- **iPhone and iPad:** a Shortcut "Zu Stovie" that sends links and photos with an import-only token. Build it with [ios-shortcut.md](ios-shortcut.md). The phone must reach `APP_BASE_URL`.
- **Desktop browsers:** the bookmarklet **Zu Stovie**; on the collection page, paste a screenshot (Ctrl+V) or drop images or a PDF.

Shared and bookmarked imports start only after a tap on **Importieren**. Photos, text and PDFs need the AI configuration above.

## Passkeys

Users can add passkeys under **Haushalt & Konto → Mein Konto** and log in with them instead of email and password. Nothing to configure, but `APP_BASE_URL` must be `https://` with a domain name (or `localhost`): browsers allow no passkeys on plain HTTP or IP addresses, and Stovie hides them there.

Passkeys belong to the host name in `APP_BASE_URL`. If you move Stovie to another domain, they stop working: everyone logs in with their password and adds them again.

## Reverse proxy

- Proxy to port 8000 and forward `Host`, `X-Forwarded-For` and `X-Forwarded-Proto`.
- `APP_BASE_URL` must equal the public origin (scheme, host, port). The app checks `Origin`/`Referer` against it, so a mismatch makes logins and edits fail with 403.
- Set `TRUSTED_PROXIES` to the proxy's address or network (comma-separated) so the real client IP is used for rate limits and the audit log. Leave it empty if the proxy is not a trusted hop.
- Send HSTS from the proxy. The app does not.
- Do not proxy port 8081. Point uptime monitors at `http://127.0.0.1:8081/health` on the host.
- Allow uploads of at least 15 MB (e.g. nginx `client_max_body_size 16m`).

## Update

Set the new version in the `image:` line of `compose.yaml` (or keep `:latest`), then:

```sh
docker compose pull && docker compose up -d
```

(When building yourself: `git pull && docker compose up -d --build`.)

Database migrations run automatically on startup. Back up first, see [backup.md](backup.md).

## Single-process mode

The image runs API, worker and health under supervisord (installed in the app's virtualenv). To run them as separate services from the same image, use `command: api`, `command: worker` and `command: health` with a shared `/data` volume. Without a worker, imports stay queued.
