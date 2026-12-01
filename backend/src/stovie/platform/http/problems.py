"""RFC 9457 Problem Details with stable type codes. No stack traces, SQL or input echoes to clients."""

from __future__ import annotations

from typing import Any

import structlog
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from stovie.platform.http.security import SECURITY_HEADERS
from stovie.platform.kernel.errors import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    RateLimitedError,
    StovieError,
    UnauthenticatedError,
    ValidationFailed,
)

log = structlog.get_logger()

_STATUS: list[tuple[type[StovieError], int]] = [
    (NotFoundError, 404),
    (ForbiddenError, 403),
    (ValidationFailed, 422),
    (ConflictError, 409),
    (UnauthenticatedError, 401),
    (RateLimitedError, 429),
]
_HTTP_CODES = {
    401: "unauthenticated",
    403: "forbidden",
    404: "not_found",
    405: "method_not_allowed",
    413: "payload_too_large",
    429: "rate_limited",
}


def problem(status: int, code: str, title: str, detail: str | None = None, **extra: Any) -> JSONResponse:
    body: dict[str, Any] = {
        "type": f"urn:stovie:problem:{code}",
        "code": code,
        "title": title,
        "status": status,
    }
    if detail:
        body["detail"] = detail
    body.update(extra)
    return JSONResponse(body, status_code=status, media_type="application/problem+json")


def install_problem_handlers(app: FastAPI) -> None:
    @app.exception_handler(StovieError)
    async def _stovie(_: Request, exc: StovieError) -> JSONResponse:
        status = next((s for t, s in _STATUS if isinstance(exc, t)), 500)
        if status == 500:
            log.error("unhandled_stovie_error", code=exc.code, exc_info=exc)
            return problem(500, "internal_error", "Internal error")
        return problem(status, exc.code, exc.title, exc.detail)

    @app.exception_handler(RequestValidationError)
    async def _validation(_: Request, exc: RequestValidationError) -> JSONResponse:
        errors = [{"loc": [str(p) for p in e["loc"]], "code": e["type"]} for e in exc.errors()]
        return problem(422, "validation_error", "Validation failed", errors=errors)

    @app.exception_handler(StarletteHTTPException)
    async def _http(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        code = _HTTP_CODES.get(exc.status_code, "http_error")
        return problem(exc.status_code, code, str(exc.detail) if exc.status_code < 500 else "Error")

    @app.exception_handler(Exception)
    async def _unhandled(_: Request, exc: Exception) -> JSONResponse:
        log.error("unhandled_exception", exc_info=exc)
        resp = problem(500, "internal_error", "Internal error")
        resp.headers.update(SECURITY_HEADERS)  # ServerErrorMiddleware sits outside our middleware
        return resp
