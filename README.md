<div align="center">

# Stovie

**Collect recipes, find them, make them better.**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

</div>

Stovie is a self-hosted recipe hub for one household. Recipes are not static entries: every edit is kept as a version, and later releases let you log each cook and turn it into the next one.

> **Status: 0.1.0 feature-complete, not yet released.** Backend, frontend and the Docker image run end to end (setup, invites, recipes, search, cook view, link import, ZIP export). Remaining before the tag: testing on real devices and the ASVS L1 review (M5).

[Install](docs/installation.md) · [Deployment](docs/deployment.md) · [Backup](docs/backup.md) · [MCP](docs/mcp.md) · [Development](docs/development.md) · [Spec](docs/SPEC.md) · [Architecture](docs/architecture.md) · [Decisions](docs/adr/README.md) · [Contributing](CONTRIBUTING.md)

## Principles

- **One responsive web app** for desktop and phone. No native apps.
- **Self-hosted first:** one `docker compose up`, data stays local (SQLite and images in a volume).
- **AI is optional:** the app works fully as a recipe collection without an LLM. AI is off until a model is configured.
- **Provider-agnostic:** models are chosen by configuration.
- **Open formats:** import and export as schema.org/Recipe (JSON-LD), plus Markdown export.

The UI is German first and built to be translatable.

## Roadmap

| Release | Theme | Contents |
|---|---|---|
| **0.1.0** (MVP) | Recipe app | Auth and users, create and manage recipes, images, tags, full-text search, portion scaling, cook view, link import via JSON-LD, export, health service |
| 0.2.0 | MCP | MCP server with per-token permissions and a per-user limit set by the admin |
| 0.3.0 | AI, stage 1 | Model configuration, import from pasted text, photos and screenshots, AI fallback for links |
| 0.4.0 | AI, further stages, and Bring! | PDF import, background imports, sharing from the phone, ingredient catalogue, "What can I cook?", recipe generation ([ADR-0021](docs/adr/0021-ai-release-stages.md)), sending ingredients to Bring! ([ADR-0028](docs/adr/0028-bring-integration.md)) |
| 0.5.0 | Passkeys | Log in with a passkey instead of email and password ([ADR-0029](docs/adr/0029-passkeys.md)) |
| 0.6.0 | Playground | Cook logs, new versions from logs, diff, timeline, AI review |

The order from 0.6.0 on is provisional.

### Milestones to 0.1.0

- [x] M0: Project setup and architecture skeleton
- [x] M1: Auth and user management
- [x] M2: Create and manage recipes
- [x] M3: Find and cook
- [x] M4: Link import (no AI)
- [ ] M5: Polish and release (export, PWA manifest, installation and backup docs done; real-device test and security review open)

Details and the definition of done are in [section 9 of the spec](docs/SPEC.md).

## Stack

| Area | Choice |
|---|---|
| Backend | Python 3.13, FastAPI, uv, SQLAlchemy 2, Alembic |
| Database | SQLite (WAL) with FTS5 |
| Frontend | SvelteKit (Svelte 5, static SPA), TypeScript, Tailwind CSS v4, shadcn-svelte, Storybook |
| Checks | import-linter, ruff, strict type checking, ESLint, oasdiff |
| Deployment | One Docker image with API and health processes (worker from 0.3.0) |

## License

[MIT](LICENSE)
