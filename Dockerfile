# syntax=docker/dockerfile:1

ARG PYTHON=python:3.13-alpine3.24

FROM --platform=$BUILDPLATFORM node:24.23-slim AS frontend
WORKDIR /src
COPY frontend/package.json frontend/package-lock.json ./
RUN --mount=type=cache,target=/root/.npm npm ci
COPY frontend/ ./
RUN npm run build

FROM ${PYTHON} AS backend
COPY --from=ghcr.io/astral-sh/uv:0.13.10 /uv /usr/local/bin/uv
ENV UV_PROJECT_ENVIRONMENT=/opt/venv UV_PYTHON_DOWNLOADS=0 UV_LINK_MODE=copy UV_COMPILE_BYTECODE=1
WORKDIR /src
COPY backend/pyproject.toml backend/uv.lock backend/README.md ./
COPY backend/src ./src
# Supervisor lives in the app venv (no pip there). Bytecode stays: the root FS is read-only at runtime.
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --no-editable \
 && uv pip install --python /opt/venv/bin/python --compile-bytecode "supervisor>=4.2,<5" \
 && find /opt/venv -name '*.pyi' -delete \
 && find /opt/venv/lib -mindepth 3 -type d \( -name tests -o -name test \) -prune -exec rm -rf {} +

# Runtime base without what the app never uses (pip, IDLE, pydoc, ensurepip, build config).
# Removing files in a RUN on top of the base would not shrink it, so the result is flattened via scratch.
FROM ${PYTHON} AS base-clean
RUN rm -rf /usr/local/bin/pip* /usr/local/bin/idle* /usr/local/bin/pydoc* /usr/local/bin/python*-config \
        /usr/local/lib/python3.13/site-packages/pip* /usr/local/lib/python3.13/ensurepip \
        /usr/local/lib/python3.13/idlelib /usr/local/lib/python3.13/pydoc_data /usr/local/lib/python3.13/turtledemo \
        /usr/local/lib/python3.13/config-3.13-* /usr/local/lib/python3.13/tkinter /usr/local/include \
 && adduser -S -u 10001 -H -s /sbin/nologin stovie \
 && mkdir /data && chown stovie /data

FROM scratch
COPY --from=base-clean / /
COPY --from=backend /opt/venv /opt/venv
COPY --from=frontend /src/build /app/frontend
COPY docker/supervisord.conf docker/entrypoint.sh /app/docker/
ENV PATH=/opt/venv/bin:/usr/local/bin:/usr/bin:/bin \
    LANG=C.UTF-8 PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 \
    APP_DATA_DIR=/data APP_FRONTEND_DIR=/app/frontend \
    APP_HOST=0.0.0.0 HEALTH_HOST=0.0.0.0
USER stovie
VOLUME /data
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s --start-period=20s --retries=3 \
  CMD ["python", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8081/health/ready', timeout=2)"]
ENTRYPOINT ["/bin/sh", "/app/docker/entrypoint.sh"]
CMD ["all"]
