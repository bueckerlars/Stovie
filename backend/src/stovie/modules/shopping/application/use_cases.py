"""Use cases of the shopping module. Everything belongs to the calling user; there is nothing to share."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence
from uuid import UUID

from stovie.modules.identity.api import Actor
from stovie.modules.ingredients import api as ingredients
from stovie.modules.shopping.application.articles import Entry, Line, Namer, add_to_list, food_name, names_in
from stovie.modules.shopping.application.ports import (
    Account,
    Connection,
    ListItem,
    ListMissing,
    NotConnected,
    ShoppingListProvider,
    ShoppingUow,
    TargetList,
)


class ShoppingService:
    def __init__(self, uow: Callable[[], ShoppingUow], provider: ShoppingListProvider) -> None:
        self._uow, self._provider = uow, provider

    def connection(self, actor: Actor) -> Connection | None:
        with self._uow() as uow:
            return uow.connections.get(actor.id)

    def _connected(self, actor: Actor) -> Connection:
        if found := self.connection(actor):
            return found
        raise NotConnected("Bring! ist nicht verbunden.")

    def lists(self, actor: Actor, account: Account | None = None) -> list[TargetList]:
        """The lists of `account`, or of the stored one."""
        return self._provider.lists(account or self._connected(actor).account)

    def connect(self, actor: Actor, list_id: str, account: Account | None = None) -> Connection:
        """Stores the account after a login; without `account` only the target list changes."""
        account = account or self._connected(actor).account
        target = next((t for t in self._provider.lists(account) if t.id == list_id), None)
        if target is None:
            raise ListMissing("Diese Liste gibt es in Bring! nicht mehr.")
        connection = Connection(actor.id, account, target)
        with self._uow() as uow:
            uow.connections.put(connection)
            uow.commit()
        return connection

    def disconnect(self, user_id: UUID) -> None:
        with self._uow() as uow:
            uow.connections.delete(user_id)
            uow.commit()

    def _namer(self, names: Iterable[str], actor: Actor) -> Namer:
        foods = {n: food for n, (food, _) in ingredients.explain(names, actor.id).items()}
        return Namer(foods, self._provider.articles())

    def preview(self, lines: Sequence[Line], actor: Actor) -> list[Entry]:
        return self._namer({food_name(line.name) for line in lines}, actor).entries(lines)

    def send(self, items: Sequence[ListItem], actor: Actor) -> TargetList:
        """Adds the items to the user's list; what is already there stays, amounts are added up."""
        connection = self._connected(actor)

        def change(current: Sequence[ListItem]) -> list[ListItem]:
            namer = self._namer(names_in([*current, *items]), actor)
            return add_to_list(namer, current, items)

        self._provider.update(connection.account, connection.target.id, change)
        return connection.target
