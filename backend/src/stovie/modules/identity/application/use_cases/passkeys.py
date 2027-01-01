"""Passkeys as a second way to log in (ADR-0029). The password stays and is the way back."""

from __future__ import annotations

import builtins
from datetime import timedelta
from typing import Any
from uuid import UUID

from stovie.modules.identity.application.dto import ClientInfo, LoginResult
from stovie.modules.identity.application.ports import IdentityUow
from stovie.modules.identity.application.use_cases.common import (
    LOGIN_FAILS_PER_IP,
    RATE_WINDOW,
    Deps,
    audit,
    check_limit,
    complete_login,
    confirm_password,
    record_attempt,
)
from stovie.modules.identity.domain.model import Actor, Passkey, hash_token, new_token
from stovie.platform.kernel.errors import NotFoundError, UnauthenticatedError, ValidationFailed

CHALLENGE_TTL = timedelta(minutes=5)
MAX_PASSKEYS = 20
LOGIN_OPTIONS_PER_IP = 200  # every open login page asks for some, and a household shares one IP


class Passkeys:
    def __init__(self, d: Deps) -> None:
        self.d = d

    def _require_available(self) -> None:
        if not self.d.passkeys.available:
            raise NotFoundError()

    def _check_room(self, existing: builtins.list[Passkey]) -> None:
        if len(existing) >= MAX_PASSKEYS:
            raise ValidationFailed(f"Mehr als {MAX_PASSKEYS} Passkeys gehen nicht.", code="too_many_passkeys")

    def _new_challenge(self, uow: IdentityUow, user_id: UUID | None) -> str:
        now, challenge = self.d.clock.now(), new_token()
        uow.passkeys.purge_challenges(now)
        uow.passkeys.add_challenge(hash_token(challenge), user_id, now + CHALLENGE_TTL)
        return challenge

    def _take_challenge(self, uow: IdentityUow, credential: dict[str, Any], user_id: UUID | None) -> str:
        """Used up even if the rest fails: commits."""
        challenge = self.d.passkeys.challenge_of(credential)
        if challenge is None or not uow.passkeys.take_challenge(
            hash_token(challenge), user_id, self.d.clock.now()
        ):
            return ""
        uow.commit()
        return challenge

    def login_options(self, client: ClientInfo) -> dict[str, Any]:
        self._require_available()
        d = self.d
        with d.uow() as uow:
            check_limit(d, uow, "passkey", client.ip, LOGIN_OPTIONS_PER_IP)
            uow.attempts.purge(d.clock.now() - RATE_WINDOW)
            record_attempt(d, uow, "passkey", client.ip)
            challenge = self._new_challenge(uow, None)
            uow.commit()
        return d.passkeys.request_options(challenge)

    def login(self, credential: dict[str, Any], remember_me: bool, client: ClientInfo) -> LoginResult:
        self._require_available()
        d = self.d
        with d.uow() as uow:
            check_limit(d, uow, "ip", client.ip, LOGIN_FAILS_PER_IP)
            challenge = self._take_challenge(uow, credential, None)
            if not challenge:
                # mostly a page left open too long, so it counts but is not audited as a failed login
                record_attempt(d, uow, "ip", client.ip)
                uow.commit()
                raise UnauthenticatedError("Die Anfrage ist abgelaufen.", code="passkey_expired")
            passkey = uow.passkeys.get_by_credential(str(credential.get("id", "")))
            user = uow.users.get(passkey.user_id) if passkey else None
            count = d.passkeys.verify_request(credential, challenge, passkey) if passkey else None
            replay = (
                passkey is not None
                and count is not None
                and (passkey.is_replay(count) or not uow.passkeys.mark_used(passkey, count, d.clock.now()))
            )
            if passkey is None or user is None or not user.is_active or count is None or replay:
                details = {"method": "passkey"} | ({"reason": "sign_count"} if replay else {})
                record_attempt(d, uow, "ip", client.ip)
                audit(d, uow, "login_failed", client, user.id if user else None, **details)
                uow.commit()
                raise UnauthenticatedError("Der Passkey wurde nicht akzeptiert.", code="passkey_rejected")
            return complete_login(d, uow, user, remember_me, client, method="passkey")

    def list(self, actor: Actor) -> list[Passkey]:
        with self.d.uow() as uow:
            return uow.passkeys.list(actor.id)

    def creation_options(self, actor: Actor, password: str) -> dict[str, Any]:
        """Asks for the password: a stolen session must not leave a passkey behind."""
        self._require_available()
        d = self.d
        with d.uow() as uow:
            user = uow.users.get(actor.id)
            if user is None:
                raise NotFoundError()
            confirm_password(d, uow, user, password)
            existing = uow.passkeys.list(user.id)
            self._check_room(existing)
            challenge = self._new_challenge(uow, user.id)
            uow.commit()
        return d.passkeys.creation_options(challenge, user, [p.credential_id for p in existing])

    def add(self, actor: Actor, name: str, credential: dict[str, Any], client: ClientInfo) -> Passkey:
        """The challenge was handed out only against the password, so it proves that step."""
        self._require_available()
        d = self.d
        with d.uow() as uow:
            challenge = self._take_challenge(uow, credential, actor.id)
            if not challenge:
                raise ValidationFailed("Die Anfrage ist abgelaufen.", code="passkey_expired")
            self._check_room(uow.passkeys.list(actor.id))  # several requests may have been open at once
            verified = d.passkeys.verify_creation(credential, challenge)
            if verified is None or uow.passkeys.get_by_credential(verified[0]) is not None:
                raise ValidationFailed("Der Passkey wurde nicht akzeptiert.", code="passkey_rejected")
            credential_id, public_key, sign_count = verified
            passkey = Passkey(
                id=d.ids.new_id(),
                user_id=actor.id,
                name=name,
                credential_id=credential_id,
                public_key=public_key,
                sign_count=sign_count,
                created_at=d.clock.now(),
            )
            uow.passkeys.add(passkey)
            audit(d, uow, "passkey_added", client, actor.id, passkey_id=str(passkey.id))
            uow.commit()
            return passkey

    def delete(self, actor: Actor, passkey_id: UUID, client: ClientInfo) -> None:
        with self.d.uow() as uow:
            if not uow.passkeys.delete(actor.id, passkey_id):
                raise NotFoundError()
            audit(self.d, uow, "passkey_removed", client, actor.id, passkey_id=str(passkey_id))
            uow.commit()
