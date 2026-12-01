"""Error base classes. `code` is the stable Problem Details type code (SPEC 5.2)."""

from __future__ import annotations


class StovieError(Exception):
    code = "internal_error"
    title = "Internal error"

    def __init__(self, detail: str | None = None, *, code: str | None = None) -> None:
        super().__init__(detail or self.title)
        self.detail = detail
        if code:
            self.code = code


class NotFoundError(StovieError):
    """Also used for "not allowed": missing and forbidden resources look the same (SPEC 8.1)."""

    code = "not_found"
    title = "Not found"


class ForbiddenError(StovieError):
    """The resource is visible to the actor but may not be changed. Use `NotFoundError` where even its
    existence must stay hidden."""

    code = "forbidden"
    title = "Forbidden"


class ValidationFailed(StovieError):
    code = "validation_error"
    title = "Validation failed"


class ConflictError(StovieError):
    code = "conflict"
    title = "Conflict"


class UnauthenticatedError(StovieError):
    code = "unauthenticated"
    title = "Authentication required"


class RateLimitedError(StovieError):
    code = "rate_limited"
    title = "Too many requests"


class ModuleConfigError(StovieError):
    """Startup error: module list has gaps, cycles or duplicates."""

    code = "module_config"
    title = "Invalid module configuration"
