"""How often each user may use the model: the admin's monthly limit (ADR-0030) and a fixed hourly one."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import UUID

from stovie.modules.identity.api import Actor
from stovie.modules.importing.application.ports import ImportingUow
from stovie.platform.kernel.errors import NotFoundError, RateLimitedError
from stovie.platform.kernel.ids import Clock

AI_JOBS_PER_HOUR = 20  # per user, to bound cost, whatever the monthly limit
DEFAULT = UUID(int=0)  # the row with the limit of everyone who has none of their own
MONTHS = ("Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober",
          "November", "Dezember")  # fmt: skip


def month_start(now: datetime) -> datetime:
    """`now` is UTC, so months are too."""
    return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)


def next_month(now: datetime) -> datetime:
    return month_start(month_start(now) + timedelta(days=32))


def _limit(limits: dict[UUID, int | None], user_id: UUID) -> int | None:
    """None: unlimited. A user's own row wins over the default, even if it says unlimited."""
    return limits[user_id] if user_id in limits else limits.get(DEFAULT)


def use_ai(uow: ImportingUow, user_id: UUID, now: datetime) -> None:
    """Counts one use of the model. Raises RateLimitedError; leaving the unit of work then drops the count."""
    month, hour = month_start(now), now - timedelta(hours=1)
    # Writing first takes SQLite's write lock, so parallel requests cannot both pass the last free use.
    uow.jobs.forget_ai_uses(min(month, hour))
    limit = _limit(uow.jobs.ai_limits(), user_id)
    if limit == 0:
        raise RateLimitedError("Die KI-Funktionen sind für dein Konto gesperrt.", code="ai_disabled")
    if limit is not None and uow.jobs.ai_uses_since(month).get(user_id, 0) >= limit:
        reset = next_month(now)
        raise RateLimitedError(
            f"Dein KI-Kontingent für diesen Monat ist aufgebraucht. Ab 1. {MONTHS[reset.month - 1]} "
            "geht es weiter.",
            code="ai_limit_reached",
        )
    if uow.jobs.count_ai_since(user_id, hour) >= AI_JOBS_PER_HOUR:
        raise RateLimitedError("Zu viele KI-Anfragen. Bitte versuche es später erneut.")
    uow.jobs.record_ai_use(user_id, now)


@dataclass(frozen=True)
class Usage:
    user_id: UUID
    used: int  # this month
    limit: int | None  # the one that applies
    has_own_limit: bool


@dataclass(frozen=True)
class Overview:
    default_limit: int | None
    users: list[Usage]  # only those with their own limit or a use this month
    resets_at: datetime


class AiLimits:
    def __init__(self, uow: Callable[[], ImportingUow], clock: Clock) -> None:
        self._uow, self._clock = uow, clock

    def mine(self, actor: Actor) -> tuple[Usage, datetime]:
        now = self._clock.now()
        with self._uow() as uow:
            limits, used = uow.jobs.ai_limits(), uow.jobs.ai_uses_since(month_start(now))
        usage = Usage(actor.id, used.get(actor.id, 0), _limit(limits, actor.id), actor.id in limits)
        return usage, next_month(now)

    def overview(self, actor: Actor) -> Overview:
        _require_admin(actor)
        now = self._clock.now()
        with self._uow() as uow:
            limits, used = uow.jobs.ai_limits(), uow.jobs.ai_uses_since(month_start(now))
        users = [
            Usage(u, used.get(u, 0), _limit(limits, u), u in limits)
            for u in sorted((limits.keys() | used.keys()) - {DEFAULT})
        ]
        return Overview(limits.get(DEFAULT), users, next_month(now))

    def set(self, actor: Actor, user_id: UUID, limit: int | None) -> None:
        """`user_id` DEFAULT: the limit of everyone without their own."""
        _require_admin(actor)
        with self._uow() as uow:
            uow.jobs.set_ai_limit(user_id, limit)
            uow.commit()

    def unset(self, actor: Actor, user_id: UUID) -> None:
        """Back to the default."""
        _require_admin(actor)
        with self._uow() as uow:
            uow.jobs.delete_ai_limit(user_id)
            uow.commit()


def _require_admin(actor: Actor) -> None:
    if not actor.is_admin:
        raise NotFoundError()  # not allowed looks like missing
