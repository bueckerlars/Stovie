"""WebAuthn with py_webauthn. The passkeys belong to the host of APP_BASE_URL (ADR-0029)."""

from __future__ import annotations

import ipaddress
from collections.abc import Collection
from typing import Any
from urllib.parse import urlsplit

import structlog
import webauthn
from webauthn.helpers import (
    base64url_to_bytes,
    bytes_to_base64url,
    options_to_json_dict,
    parse_authentication_credential_json,
    parse_client_data_json,
)
from webauthn.helpers.structs import (
    AuthenticatorSelectionCriteria,
    PublicKeyCredentialDescriptor,
    ResidentKeyRequirement,
    UserVerificationRequirement,
)

from stovie.modules.identity.domain.model import Passkey, User

log = structlog.get_logger()

_TIMEOUT_MS = 5 * 60 * 1000


def _is_ip(host: str) -> bool:
    try:
        ipaddress.ip_address(host)
    except ValueError:
        return False
    return True


class WebAuthnAuthenticator:
    def __init__(self, origin: str) -> None:
        url = urlsplit(origin)
        self._origin, self._rp_id = origin, url.hostname or ""
        # browsers refuse anything else
        self.available = self._rp_id == "localhost" or (
            url.scheme == "https" and self._rp_id != "" and not _is_ip(self._rp_id)
        )

    def creation_options(self, challenge: str, user: User, exclude: Collection[str]) -> dict[str, Any]:
        return options_to_json_dict(
            webauthn.generate_registration_options(
                rp_id=self._rp_id,
                rp_name="Stovie",
                user_id=user.id.bytes,
                user_name=user.email,
                user_display_name=user.display_name,
                challenge=challenge.encode(),
                timeout=_TIMEOUT_MS,
                authenticator_selection=AuthenticatorSelectionCriteria(
                    resident_key=ResidentKeyRequirement.REQUIRED,  # login asks for no email
                    user_verification=UserVerificationRequirement.REQUIRED,
                ),
                exclude_credentials=[
                    PublicKeyCredentialDescriptor(id=base64url_to_bytes(c)) for c in exclude
                ],
            )
        )

    def request_options(self, challenge: str) -> dict[str, Any]:
        return options_to_json_dict(
            webauthn.generate_authentication_options(
                rp_id=self._rp_id,
                challenge=challenge.encode(),
                timeout=_TIMEOUT_MS,
                user_verification=UserVerificationRequirement.REQUIRED,
            )
        )

    def challenge_of(self, credential: dict[str, Any]) -> str | None:
        try:
            raw = base64url_to_bytes(credential["response"]["clientDataJSON"])
            return parse_client_data_json(raw).challenge.decode()
        except Exception as exc:  # untrusted input, the parsers raise many types
            _log_rejected(exc)
            return None

    def verify_creation(self, credential: dict[str, Any], challenge: str) -> tuple[str, bytes, int] | None:
        try:
            v = webauthn.verify_registration_response(
                credential=credential,
                expected_challenge=challenge.encode(),
                expected_rp_id=self._rp_id,
                expected_origin=self._origin,
                require_user_verification=True,
            )
        except Exception as exc:
            _log_rejected(exc)
            return None
        return bytes_to_base64url(v.credential_id), v.credential_public_key, v.sign_count

    def verify_request(self, credential: dict[str, Any], challenge: str, passkey: Passkey) -> int | None:
        try:
            parsed = parse_authentication_credential_json(credential)
            if parsed.response.user_handle != passkey.user_id.bytes:
                raise ValueError("user handle does not match the passkey's owner")
            v = webauthn.verify_authentication_response(
                credential=parsed,
                expected_challenge=challenge.encode(),
                expected_rp_id=self._rp_id,
                expected_origin=self._origin,
                credential_public_key=passkey.public_key,
                credential_current_sign_count=0,  # the use case compares, to record a replay as such
                require_user_verification=True,
            )
        except Exception as exc:
            _log_rejected(exc)
            return None
        return v.new_sign_count


def _log_rejected(exc: Exception) -> None:
    # the reason helps with a wrong APP_BASE_URL; the user only sees that it failed
    log.warning("passkey_rejected", error=type(exc).__name__, reason=str(exc)[:200])
