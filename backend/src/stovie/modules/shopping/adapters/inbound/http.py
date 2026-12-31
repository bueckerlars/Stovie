"""HTTP adapter: the user's Bring! connection, and sending ingredients to it."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field, SecretStr, model_validator

from stovie.modules.identity.api import CurrentActor
from stovie.modules.shopping.application.articles import Entry, Line
from stovie.modules.shopping.application.ports import Account, Connection, ListItem, TargetList
from stovie.modules.shopping.application.use_cases import ShoppingService
from stovie.platform.http.app import get_container
from stovie.platform.http.ratelimit import RateLimiter
from stovie.platform.kernel.container import Container

LOGIN_LIMIT, LOGIN_WINDOW = 10, 15 * 60  # attempts with a typed password, per user and seconds
MAX_LINES = 200


def service(c: Annotated[Container, Depends(get_container)]) -> ShoppingService:
    return c.get(ShoppingService)


Svc = Annotated[ShoppingService, Depends(service)]


class Req(BaseModel):
    model_config = ConfigDict(extra="forbid")


Email = Annotated[str, Field(min_length=3, max_length=254)]
Password = Annotated[SecretStr, Field(min_length=1, max_length=200)]


class AccountIn(Req):
    email: Email
    password: Password


class ConnectionIn(Req):
    list_id: str = Field(min_length=1, max_length=64)
    email: Email | None = None  # both or neither; neither: only the list changes
    password: Password | None = None

    @model_validator(mode="after")
    def _both(self) -> ConnectionIn:
        if (self.email is None) != (self.password is None):
            raise ValueError("email and password belong together")
        return self


class ListOut(BaseModel):
    id: str
    name: str

    @classmethod
    def of(cls, t: TargetList) -> ListOut:
        return cls(id=t.id, name=t.name)


class ListsOut(BaseModel):
    items: list[ListOut]


class ConnectionOut(BaseModel):
    connected: bool
    email: str | None = None
    list: ListOut | None = None

    @classmethod
    def of(cls, c: Connection | None) -> ConnectionOut:
        if c is None:
            return cls(connected=False)
        return cls(connected=True, email=c.account.email, list=ListOut.of(c.target))


class LineIn(Req):
    quantity: str = Field("", max_length=50)
    unit: str | None = Field(None, max_length=32)
    name: str = Field(min_length=1, max_length=200)
    note: str | None = Field(None, max_length=300)


class PreviewIn(Req):
    lines: list[LineIn] = Field(max_length=MAX_LINES)


class EntryOut(BaseModel):
    article: str
    specification: str
    staple: bool
    lines: list[int]  # indexes of the lines sent

    @classmethod
    def of(cls, e: Entry) -> EntryOut:
        return cls(article=e.article, specification=e.specification, staple=e.staple, lines=list(e.lines))


class PreviewOut(BaseModel):
    items: list[EntryOut]


class ItemIn(Req):
    article: str = Field(min_length=1, max_length=200)
    specification: str = Field("", max_length=1000)


class SendIn(Req):
    items: list[ItemIn] = Field(min_length=1, max_length=MAX_LINES)


def build_router() -> APIRouter:
    router = APIRouter(tags=["shopping"])
    logins = RateLimiter(LOGIN_LIMIT, LOGIN_WINDOW)

    @router.get("/integrations/bring")
    def connection(actor: CurrentActor, svc: Svc) -> ConnectionOut:
        return ConnectionOut.of(svc.connection(actor))

    @router.post("/integrations/bring/test")
    def test(body: AccountIn, actor: CurrentActor, svc: Svc) -> ListsOut:
        logins.hit(str(actor.id))
        found = svc.lists(actor, Account(body.email, body.password.get_secret_value()))
        return ListsOut(items=[ListOut.of(t) for t in found])

    @router.get("/integrations/bring/lists")
    def lists(actor: CurrentActor, svc: Svc) -> ListsOut:
        return ListsOut(items=[ListOut.of(t) for t in svc.lists(actor)])

    @router.put("/integrations/bring")
    def connect(body: ConnectionIn, actor: CurrentActor, svc: Svc) -> ConnectionOut:
        account = None
        if body.email and body.password:
            logins.hit(str(actor.id))
            account = Account(body.email, body.password.get_secret_value())
        return ConnectionOut.of(svc.connect(actor, body.list_id, account))

    @router.delete("/integrations/bring", status_code=204)
    def disconnect(actor: CurrentActor, svc: Svc) -> None:
        svc.disconnect(actor.id)

    @router.post("/shopping/preview")
    def preview(body: PreviewIn, actor: CurrentActor, svc: Svc) -> PreviewOut:
        entries = svc.preview([Line(i.quantity, i.unit, i.name, i.note) for i in body.lines], actor)
        return PreviewOut(items=[EntryOut.of(e) for e in entries])

    @router.post("/shopping/send")
    def send(body: SendIn, actor: CurrentActor, svc: Svc) -> ListOut:
        return ListOut.of(svc.send([ListItem(i.article, i.specification) for i in body.items], actor))

    return router
