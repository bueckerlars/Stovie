# ADR-0018: Container base image

- Status: accepted
- Date: 2026-12-02

## Context

The first image (`python:3.13-slim-bookworm`, separate supervisor venv) was 380 MB on disk and 83 MB compressed. Target hosts include a Raspberry Pi 4 (arm64), so pull size and start time matter. The root FS runs read-only, so bytecode has to be compiled at build time.

## Decision

- Runtime base is `python:3.13-alpine3.24` (musl). Every compiled runtime dependency in `backend/uv.lock` (pydantic-core, lxml, Pillow, SQLAlchemy, bcrypt, MarkupSafe, charset-normalizer) ships `musllinux` wheels for x86_64 and aarch64, so nothing is built from source. (Only the dev tool mypy lacks an aarch64 musl wheel, it is not installed with `--no-dev`.) The Alpine SQLite (3.53) has FTS5 and the JSON functions, checked in the container.
- Measured with identical Dockerfile otherwise (arm64 host, disk / compressed): old image 380 MB / 83 MB, slim-bookworm with the same optimisations 339 MB / 74 MB, alpine 205 MB / 48 MB (amd64 build: 201 MB).
- Supervisor is installed into the app venv (`uv pip install`), the separate venv is gone. No pip in the venv.
- The base is cleaned (pip, ensurepip, IDLE, pydoc data, tkinter, headers, `config-*`) in a build stage and flattened with `FROM scratch` + `COPY --from`, because deleting files in a later layer would not shrink the image. The app layers sit on top of that single base layer, so updates still only ship the venv and frontend layers. Cost: the base layer no longer shares with other `python:alpine` images on the host.
- `*.pyi` and `tests`/`test` directories are removed from the venv. Bytecode of the venv and stdlib is kept.
- Builds are pinned: `uv` to an exact version, `node` and `python` to minor versions. BuildKit cache mounts speed up npm and uv. The frontend stage runs on the build platform (its output is platform independent), so the arm64 image does not run `npm` under QEMU.

## Consequences

- musl differs from glibc in DNS and locale details. The container ran the setup, login, recipe and Pillow upload paths and a `recipe_scrapers`/`lxml`/`PIL` import without issues on both architectures. A future dependency without musllinux wheels forces either a glibc base (`slim-bookworm`, the Dockerfile `PYTHON` build arg and `adduser` line change) or a builder stage with compilers.
- No shell tooling beyond BusyBox remains, debugging uses `docker exec` with `sh`.
