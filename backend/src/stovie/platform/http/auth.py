"""Auth hook. Deny by default: every router is mounted behind `require_actor` unless it is a PublicRouter.

The identity module provides the real dependency in `register()`:
    container.dependency_overrides[require_actor] = identity_dependency
    container.dependency_overrides[csrf_guard] = csrf_dependency
"""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends

from stovie.platform.kernel.errors import UnauthenticatedError


class PublicRouter(APIRouter):
    """Explicitly public routes (login, capabilities). Everything else requires an actor."""


def require_actor() -> Any:
    raise UnauthenticatedError()


def optional_actor() -> Any:
    """Actor if the request is logged in, else None. Identity overrides it; for public routes that adapt."""
    return None


def csrf_guard() -> None:
    """Runs on every /api/v1 route. A no-op here; identity overrides it with the CSRF check."""


ActorDep = Annotated[Any, Depends(require_actor)]
