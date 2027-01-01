"""Passkeys end to end over HTTP, with a software authenticator instead of a browser."""

import hashlib
import json
import os
from datetime import timedelta

import cbor2
import pytest
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from webauthn.helpers import base64url_to_bytes, bytes_to_base64url

from stovie.bootstrap.container import build
from stovie.bootstrap.settings import Settings
from stovie.modules.identity.adapters.outbound.passkeys import WebAuthnAuthenticator
from stovie.modules.identity.adapters.outbound.persistence import SqlPasskeyRepository
from stovie.modules.identity.application.use_cases import IdentityServices
from stovie.modules.identity.module import IdentityModule
from stovie.platform.http.app import create_app
from stovie.platform.persistence.alembic_setup import upgrade_to_head
from test_identity_http import PW, Api, invite_link, register

ORIGIN = "http://localhost:5173"


class Device:
    def __init__(self, origin=ORIGIN, rp_id="localhost", verified=True):
        self.key = ec.generate_private_key(ec.SECP256R1())
        self.id, self.count = os.urandom(32), 0
        self.origin, self.rp_id, self.verified = origin, rp_id, verified
        self.user_handle = b""

    def _client_data(self, kind, challenge):
        return json.dumps({"type": kind, "challenge": challenge, "origin": self.origin}).encode()

    def _auth_data(self, extra=b"", flags=0):
        flags |= 0x01 | (0x04 if self.verified else 0)
        rp_hash = hashlib.sha256(self.rp_id.encode()).digest()
        return rp_hash + bytes([flags]) + self.count.to_bytes(4, "big") + extra

    def _credential(self, **response):
        encoded = {k: bytes_to_base64url(v) for k, v in response.items()}
        cid = bytes_to_base64url(self.id)
        return {
            "id": cid, "rawId": cid, "type": "public-key", "response": encoded,
            "clientExtensionResults": {}, "authenticatorAttachment": "platform",
        }  # fmt: skip

    def create(self, options):
        self.user_handle = base64url_to_bytes(options["user"]["id"])
        pub = self.key.public_key().public_numbers()
        cose = cbor2.dumps({1: 2, 3: -7, -1: 1, -2: pub.x.to_bytes(32, "big"), -3: pub.y.to_bytes(32, "big")})
        attested = bytes(16) + len(self.id).to_bytes(2, "big") + self.id + cose
        return self._credential(
            clientDataJSON=self._client_data("webauthn.create", options["challenge"]),
            attestationObject=cbor2.dumps(
                {"fmt": "none", "attStmt": {}, "authData": self._auth_data(attested, 0x40)}
            ),
        )

    def get(self, options):
        client, auth = self._client_data("webauthn.get", options["challenge"]), self._auth_data()
        signed = self.key.sign(auth + hashlib.sha256(client).digest(), ec.ECDSA(hashes.SHA256()))
        return self._credential(
            clientDataJSON=client, authenticatorData=auth, signature=signed, userHandle=self.user_handle
        )


class Clock:
    def __init__(self, inner):
        self.inner, self.offset = inner, timedelta()

    def now(self):
        return self.inner.now() + self.offset


def make(tmp_path, base_url=ORIGIN):
    s = Settings(
        app_secret_key="x" * 32, data_dir=tmp_path / "data", frontend_dir=None, app_base_url=base_url,
        app_env="dev",
    )  # fmt: skip
    w = build(s, [IdentityModule(bcrypt_cost=4)])
    upgrade_to_head(w.engine)
    return create_app(container=w.container, routers=[r for m in w.modules for r in m.routers()], version="t")


def browser(app):
    return Api(app, base_url=ORIGIN, origin=ORIGIN)


@pytest.fixture
def app(tmp_path):
    return make(tmp_path)


@pytest.fixture
def admin(app):
    a = browser(app)
    body = {"email": "admin@example.com", "password": PW, "display_name": "Admin"}
    assert a.post("/auth/setup", body).status_code == 201
    assert a.login().status_code == 200
    return a


def enrol(api, device, name="Handy", pw=PW):
    options = api.post("/me/passkeys/options", {"current_password": pw})
    assert options.status_code == 200, options.text
    return api.post("/me/passkeys", {"name": name, "credential": device.create(options.json())})


def sign_in(api, device, remember=False):
    options = api.post("/auth/passkey/options").json()
    return api.post("/auth/passkey/login", {"credential": device.get(options), "remember_me": remember})


def audit(api):
    return [(e["type"], e["details"]) for e in api.get("/admin/audit").json()["items"]]


def test_add_log_in_list_and_remove(app, admin):
    device = Device()
    options = admin.post("/me/passkeys/options", {"current_password": PW}).json()
    assert options["rp"]["id"] == "localhost"
    assert options["authenticatorSelection"]["residentKey"] == "required"
    assert options["authenticatorSelection"]["userVerification"] == "required"
    added = admin.post("/me/passkeys", {"name": "Handy", "credential": device.create(options)})
    assert added.status_code == 201, added.text
    assert set(added.json()) == {"id", "name", "created_at", "last_used_at"}

    phone = browser(app)
    assert phone.get("/auth/status").json()["passkeys"] is True
    assert (
        "allowCredentials" not in phone.post("/auth/passkey/options").json()
        or not phone.post("/auth/passkey/options").json()["allowCredentials"]
    )
    r = sign_in(phone, device, remember=True)
    assert r.status_code == 200 and r.json()["email"] == "admin@example.com"
    assert any("refresh=" in c and "Max-Age" in c for c in r.headers.get_list("set-cookie"))
    assert phone.get("/me").status_code == 200
    [listed] = phone.get("/me/passkeys").json()
    assert listed["name"] == "Handy" and listed["last_used_at"]
    assert ("login", {"method": "passkey"}) in audit(admin)

    # the next one tells the browser which devices already have a passkey
    options = admin.post("/me/passkeys/options", {"current_password": PW}).json()
    assert [c["id"] for c in options["excludeCredentials"]] == [bytes_to_base64url(device.id)]

    assert admin.delete(f"/me/passkeys/{listed['id']}").status_code == 204
    assert admin.delete(f"/me/passkeys/{listed['id']}").status_code == 404
    assert sign_in(browser(app), device).json()["code"] == "passkey_rejected"
    assert {"passkey_added", "passkey_removed"} <= {t for t, _ in audit(admin)}


def test_adding_needs_the_password_and_is_rate_limited(admin):
    r = admin.post("/me/passkeys/options", {"current_password": "wrong password!!"})
    assert r.status_code == 422 and r.json()["code"] == "wrong_password"
    for _ in range(4):
        admin.post("/me/passkeys/options", {"current_password": "wrong password!!"})
    assert admin.post("/me/passkeys/options", {"current_password": PW}).status_code == 429


def test_challenges_are_single_use_expire_and_are_bound(app, admin):
    device = Device()
    enrol(admin, device)
    phone = browser(app)
    credential = device.get(phone.post("/auth/passkey/options").json())
    assert phone.post("/auth/passkey/login", {"credential": credential}).status_code == 200
    again = phone.post("/auth/passkey/login", {"credential": credential})
    assert again.status_code == 401 and again.json()["code"] == "passkey_expired"

    # a login challenge adds no passkey: that would skip the password
    other = Device()
    login = phone.post("/auth/passkey/options").json()
    forged = other.create({"challenge": login["challenge"], "user": {"id": "AAAA"}})
    assert admin.post("/me/passkeys", {"name": "X", "credential": forged}).json()["code"] == "passkey_expired"

    # one user's challenge does not work for another
    member = browser(app)
    assert register(member, "ben@example.com", invite_link(admin)).status_code == 202
    member.login("ben@example.com")
    options = admin.post("/me/passkeys/options", {"current_password": PW}).json()
    r = member.post("/me/passkeys", {"name": "X", "credential": other.create(options)})
    assert r.json()["code"] == "passkey_expired"


def test_expired_challenge(app, admin):
    device = Device()
    enrol(admin, device)
    services = app.state.container.get(IdentityServices)
    clock = Clock(services.passkeys.d.clock)
    object.__setattr__(services.passkeys.d, "clock", clock)
    phone = browser(app)
    credential = device.get(phone.post("/auth/passkey/options").json())
    clock.offset = timedelta(minutes=6)
    assert phone.post("/auth/passkey/login", {"credential": credential}).json()["code"] == "passkey_expired"


@pytest.mark.parametrize(
    "change",
    [
        {"origin": "https://evil.example"},
        {"rp_id": "evil.example"},
        {"verified": False},
        {"user_handle": b"x" * 16},
    ],
)
def test_login_rejects(app, admin, change):
    device = Device()
    enrol(admin, device)
    for k, v in change.items():
        setattr(device, k, v)
    r = sign_in(browser(app), device)
    assert r.status_code == 401 and r.json()["code"] == "passkey_rejected"
    assert audit(admin)[0] == ("login_failed", {"method": "passkey"})


def test_login_rejects_a_foreign_signature(app, admin):
    device = Device()
    enrol(admin, device)
    device.key = ec.generate_private_key(ec.SECP256R1())
    assert sign_in(browser(app), device).json()["code"] == "passkey_rejected"


@pytest.mark.parametrize(
    "change", [{"origin": "https://evil.example"}, {"rp_id": "evil.example"}, {"verified": False}]
)
def test_adding_rejects(admin, change):
    r = enrol(admin, Device(**change))
    assert r.status_code == 422 and r.json()["code"] == "passkey_rejected"
    assert admin.get("/me/passkeys").json() == []


def test_counter_that_does_not_grow_is_rejected(app, admin):
    device = Device()
    enrol(admin, device)
    device.count = 5
    assert sign_in(browser(app), device).status_code == 200
    assert sign_in(browser(app), device).json()["code"] == "passkey_rejected"
    assert audit(admin)[0] == ("login_failed", {"method": "passkey", "reason": "sign_count"})
    device.count = 6
    assert sign_in(browser(app), device).status_code == 200


def test_parallel_logins_with_the_same_counter(app, admin, monkeypatch):
    device = Device()
    enrol(admin, device)
    device.count = 1
    read = SqlPasskeyRepository.get_by_credential

    def raced(self, credential_id):
        found = read(self, credential_id)
        self.mark_used(found, 1, found.created_at)  # the other login gets there first
        return found

    monkeypatch.setattr(SqlPasskeyRepository, "get_by_credential", raced)
    assert sign_in(browser(app), device).json()["code"] == "passkey_rejected"
    assert audit(admin)[0] == ("login_failed", {"method": "passkey", "reason": "sign_count"})


def test_garbage_is_rejected_and_limited(app):
    a = browser(app)
    for credential in [{}, {"response": "x"}, {"id": 1, "response": {"clientDataJSON": "%%%"}}]:
        assert a.post("/auth/passkey/login", {"credential": credential}).status_code == 401
    assert a.post("/auth/passkey/login", {"credential": {"x": "y" * 20_000}}).status_code == 422
    for _ in range(17):
        a.post("/auth/passkey/login", {"credential": {}})
    assert a.post("/auth/passkey/login", {"credential": {}}).status_code == 429


def test_deactivation_and_reset(app, admin):
    member, device = browser(app), Device()
    register(member, "ben@example.com", invite_link(admin))
    member_id = member.login("ben@example.com").json()["id"]
    enrol(member, device)
    # a password change keeps passkeys
    new = "another long password"
    assert member.post("/me/password", {"current_password": PW, "new_password": new}).status_code == 204
    assert sign_in(browser(app), device).status_code == 200

    admin.patch(f"/admin/users/{member_id}", {"is_active": False})
    assert sign_in(browser(app), device).json()["code"] == "passkey_rejected"
    admin.patch(f"/admin/users/{member_id}", {"is_active": True})
    assert sign_in(browser(app), device).status_code == 200

    # passkeys belong to their user only
    [p] = member.get("/me/passkeys").json() if member.login("ben@example.com", new).status_code == 200 else []
    assert admin.delete(f"/me/passkeys/{p['id']}").status_code == 404

    link = admin.post(f"/admin/users/{member_id}/reset-link").json()["link"].split("token=")[1]
    assert member.post("/auth/reset", {"reset_token": link, "new_password": PW}).status_code == 204
    assert sign_in(browser(app), device).json()["code"] == "passkey_rejected"
    member.login("ben@example.com")
    assert member.get("/me/passkeys").json() == []


def test_at_most_twenty(admin):
    early = admin.post("/me/passkeys/options", {"current_password": PW}).json()
    for _ in range(20):
        assert enrol(admin, Device()).status_code == 201
    r = admin.post("/me/passkeys", {"name": "X", "credential": Device().create(early)})
    assert r.status_code == 422 and r.json()["code"] == "too_many_passkeys"
    r = admin.post("/me/passkeys/options", {"current_password": PW})
    assert r.status_code == 422 and r.json()["code"] == "too_many_passkeys"


@pytest.mark.parametrize(
    ("origin", "available"),
    [
        ("https://stovie.example.com", True),
        ("https://stovie.example.com:8443", True),
        ("http://localhost:8000", True),
        ("http://stovie.example.com", False),
        ("https://192.168.1.5", False),
        ("https://[::1]:8000", False),
    ],
)
def test_availability(origin, available):
    assert WebAuthnAuthenticator(origin).available is available


def test_hidden_without_a_usable_domain(tmp_path):
    a = Api(make(tmp_path, "http://testserver"))
    assert a.get("/auth/status").json()["passkeys"] is False
    assert a.post("/auth/passkey/options").status_code == 404
