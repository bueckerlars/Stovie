"""SQLAlchemy table and repository for the connections. Passwords are encrypted here (spec 3.6)."""

from __future__ import annotations

from base64 import urlsafe_b64encode
from hashlib import sha256
from uuid import UUID

from cryptography.fernet import Fernet, InvalidToken
from sqlalchemy import String, Text, Uuid, delete
from sqlalchemy.orm import Mapped, Session, mapped_column, sessionmaker

from stovie.modules.shopping.application.ports import Account, Connection, TargetList
from stovie.platform.kernel.events import EventBus
from stovie.platform.persistence import Base
from stovie.platform.persistence.engine import SqlAlchemyUnitOfWork


class ConnectionRow(Base):
    __tablename__ = "shopping_connection"
    user_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    provider: Mapped[str] = mapped_column(String(32))
    email: Mapped[str] = mapped_column(String(254))
    secret_encrypted: Mapped[str] = mapped_column(Text)
    list_id: Mapped[str] = mapped_column(String(64))
    list_name: Mapped[str] = mapped_column(Text)


def make_cipher(app_secret: str) -> Fernet:
    return Fernet(urlsafe_b64encode(sha256(b"stovie.shopping:" + app_secret.encode()).digest()))


class SqlConnectionRepository:
    def __init__(self, session: Session, cipher: Fernet) -> None:
        self._s, self._cipher = session, cipher

    def get(self, user_id: UUID) -> Connection | None:
        row = self._s.get(ConnectionRow, user_id)
        if row is None:
            return None
        try:
            password = self._cipher.decrypt(row.secret_encrypted).decode()
        except InvalidToken:  # APP_SECRET_KEY has changed
            return None
        return Connection(user_id, Account(row.email, password), TargetList(row.list_id, row.list_name))

    def put(self, connection: Connection) -> None:
        self._s.merge(
            ConnectionRow(
                user_id=connection.user_id,
                provider="bring",
                email=connection.account.email,
                secret_encrypted=self._cipher.encrypt(connection.account.password.encode()).decode(),
                list_id=connection.target.id,
                list_name=connection.target.name,
            )
        )

    def delete(self, user_id: UUID) -> None:
        self._s.execute(delete(ConnectionRow).where(ConnectionRow.user_id == user_id))


class SqlShoppingUow(SqlAlchemyUnitOfWork):
    def __init__(self, session_factory: sessionmaker[Session], bus: EventBus, cipher: Fernet) -> None:
        super().__init__(session_factory, bus)
        self.connections = SqlConnectionRepository(self.session, cipher)
