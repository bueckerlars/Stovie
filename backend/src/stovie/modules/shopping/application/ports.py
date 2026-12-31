"""Ports of the shopping application layer."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from types import TracebackType
from typing import Protocol, Self
from uuid import UUID

from stovie.platform.kernel.errors import ConflictError, ValidationFailed


@dataclass(frozen=True, slots=True)
class Account:
    email: str
    password: str = field(repr=False)


@dataclass(frozen=True, slots=True)
class TargetList:
    id: str
    name: str


@dataclass(frozen=True, slots=True)
class Connection:
    """One user's account at the shopping list app and the list Stovie writes to."""

    user_id: UUID
    account: Account
    target: TargetList


@dataclass(frozen=True, slots=True)
class ListItem:
    article: str
    specification: str
    id: str | None = None  # None: not on the list yet


class LoginRejected(ValidationFailed):
    code = "bring_login_failed"


class ProviderUnavailable(ConflictError):
    code = "bring_unavailable"


class WriteUnconfirmed(ConflictError):
    """The write failed on the way: it may have arrived all the same."""

    code = "bring_send_unconfirmed"


class ListMissing(ConflictError):
    code = "bring_list_missing"


class NotConnected(ConflictError):
    code = "bring_not_connected"


class ShoppingListProvider(Protocol):
    """All calls raise LoginRejected or ProviderUnavailable."""

    def articles(self) -> Mapping[str, str]:
        """The app's own article names by normalised name. No login needed."""

    def lists(self, account: Account) -> list[TargetList]: ...

    def update(
        self, account: Account, list_id: str, change: Callable[[Sequence[ListItem]], Sequence[ListItem]]
    ) -> None:
        """Calls `change` with the items still to buy and writes what it returns; an item without id is new.
        Writes nothing if there is nothing to change.
        Raises ListMissing, and WriteUnconfirmed if only the write failed."""


class ConnectionRepository(Protocol):
    def get(self, user_id: UUID) -> Connection | None:
        """None as well if the stored password can no longer be decrypted: the user has to connect again."""

    def put(self, connection: Connection) -> None: ...
    def delete(self, user_id: UUID) -> None: ...


class ShoppingUow(Protocol):
    @property
    def connections(self) -> ConnectionRepository: ...

    def commit(self) -> None: ...
    def rollback(self) -> None: ...
    def __enter__(self) -> Self: ...
    def __exit__(
        self, exc_type: type[BaseException] | None, exc: BaseException | None, tb: TracebackType | None
    ) -> None: ...
