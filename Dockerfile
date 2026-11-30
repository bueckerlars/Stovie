# syntax=docker/dockerfile:1

FROM node:24-slim AS frontend
WORKDIR /src
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.13-slim-bookworm AS backend
COPY --from=ghcr.io/astral-sh/uv:0.8 /uv /usr/local/bin/uv
ENV UV_PROJECT_ENVIRONMENT=/opt/venv UV_PYTHON_DOWNLOADS=0 UV_LINK_MODE=copy UV_COMPILE_BYTECODE=1
WORKDIR /src
COPY backend/pyproject.toml backend/uv.lock backend/README.md ./
COPY backend/src ./src
RUN uv sync --frozen --no-dev --no-editable \
 && python -m venv /opt/supervisor \
 && /opt/supervisor/bin/pip install --no-cache-dir "supervisor>=4.2,<5"

FROM python:3.13-slim-bookworm
# Supervisor: supervisord (pip only, no extra download). Starts health first, restarts crashed processes, forwards SIGTERM.
RUN useradd --system --uid 10001 --no-create-home stovie && mkdir /data && chown stovie /data
COPY --from=backend /opt/venv /opt/venv
COPY --from=backend /opt/supervisor /opt/supervisor
COPY --from=frontend /src/build /app/frontend
COPY docker/supervisord.conf docker/entrypoint.sh /app/docker/
ENV PATH=/opt/venv/bin:$PATH \
    PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 \
    APP_DATA_DIR=/data APP_FRONTEND_DIR=/app/frontend \
    APP_HOST=0.0.0.0 HEALTH_HOST=0.0.0.0
USER stovie
VOLUME /data
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s --start-period=20s --retries=3 \
  CMD ["python", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8081/health/ready', timeout=2)"]
ENTRYPOINT ["/bin/sh", "/app/docker/entrypoint.sh"]
CMD ["all"]
