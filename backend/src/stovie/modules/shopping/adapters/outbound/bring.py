"""Bring! through the unofficial `bring-api` (ADR-0006). `bring_api` is imported on first use only."""

from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator, Callable, Coroutine, Iterator, Mapping, Sequence
from contextlib import asynccontextmanager, contextmanager
from functools import cached_property
from importlib.resources import files
from typing import TYPE_CHECKING, Any
from uuid import uuid4

import structlog

from stovie.modules.ingredients.api import normalise
from stovie.modules.shopping.application.ports import (
    Account,
    ListItem,
    ListMissing,
    LoginRejected,
    ProviderUnavailable,
    TargetList,
    WriteUnconfirmed,
)

if TYPE_CHECKING:
    from bring_api import Bring

log = structlog.get_logger()

_LOCALE = "de-DE"
_REQUEST_SECONDS, _TOTAL_SECONDS = 10, 40


@contextmanager
def _errors(failed: type[ProviderUnavailable | WriteUnconfirmed]) -> Iterator[None]:
    """Maps the library's errors. Its messages stay out of the answer and the log: they may quote input."""
    from bring_api import BringAuthException, BringException
    from bring_api.exceptions import BringMissingFieldException

    try:
        yield
    except BringAuthException as exc:
        raise LoginRejected("Bring! hat die Anmeldung abgelehnt.") from exc
    except (BringException, BringMissingFieldException, TimeoutError, ValueError) as exc:
        log.warning("bring_failed", error=type(exc).__name__, write=failed is WriteUnconfirmed)
        raise failed("Bring! antwortet nicht wie erwartet.") from exc


class BringProvider:
    def __init__(self, base_url: str | None = None) -> None:
        self._base_url = base_url  # tests

    @cached_property
    def _articles(self) -> dict[str, str]:
        text = files("bring_api").joinpath("locales", f"articles.{_LOCALE}.json").read_text("utf-8")
        return {normalise(name): name for name in json.loads(text).values()}

    def articles(self) -> Mapping[str, str]:
        return self._articles

    @asynccontextmanager
    async def _login(self, account: Account) -> AsyncIterator[Bring]:
        import aiohttp
        from bring_api import Bring

        timeout = aiohttp.ClientTimeout(total=_REQUEST_SECONDS)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            url = {"base_url": self._base_url} if self._base_url else {}
            bring = Bring(session, account.email, account.password, **url)
            await bring.login()
            # Article names are translated per list language. Ours are German whatever the list is set to.
            bring.user_list_settings, bring.user_locale = {}, _LOCALE
            await bring.reload_article_translations()
            yield bring

    @staticmethod
    def _run[T](work: Callable[[asyncio.Timeout], Coroutine[Any, Any, T]]) -> T:
        async def limited() -> T:
            async with asyncio.timeout(_TOTAL_SECONDS) as limit:
                return await work(limit)

        with _errors(ProviderUnavailable):
            return asyncio.run(limited())

    @staticmethod
    async def _lists(bring: Bring) -> list[TargetList]:
        return [TargetList(found.listUuid, found.name) for found in (await bring.load_lists()).lists]

    def lists(self, account: Account) -> list[TargetList]:
        async def work(_: asyncio.Timeout) -> list[TargetList]:
            async with self._login(account) as bring:
                return await self._lists(bring)

        return self._run(work)

    def update(
        self, account: Account, list_id: str, change: Callable[[Sequence[ListItem]], Sequence[ListItem]]
    ) -> None:
        async def work(limit: asyncio.Timeout) -> None:
            from bring_api import BringItem, BringItemOperation

            async with self._login(account) as bring:
                if list_id not in {found.id for found in await self._lists(bring)}:
                    raise ListMissing("Die gewählte Liste gibt es in Bring! nicht mehr.")
                current = (await bring.get_list(list_id)).items.purchase
                items = change([ListItem(i.itemId, i.specification, i.uuid) for i in current])
                if not items:
                    return
                # Without an id Bring! overwrites the entry of the same article. The library repeats a failed
                # write itself; the ids and full specifications make that harmless.
                body = [
                    BringItem(itemId=i.article, spec=i.specification, uuid=i.id or str(uuid4()))
                    for i in items
                ]
                limit.reschedule(None)  # from here on a timeout must come from the write itself
                with _errors(WriteUnconfirmed):
                    await bring.batch_update_list(list_id, body, BringItemOperation.ADD)

        self._run(work)
