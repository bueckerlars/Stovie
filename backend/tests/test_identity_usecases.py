from datetime import timedelta

import pytest

from identity_fakes import make_deps
from stovie.modules.identity.application.dto import ClientInfo
from stovie.modules.identity.application.use_cases import build_services
from stovie.modules.identity.domain.model import RegistrationMode, Role
from stovie.modules.identity.events import UserDeactivated, UserRegistered
from stovie.platform.kernel.errors import (
    ConflictError,
    NotFoundError,
    RateLimitedError,
    UnauthenticatedError,
    ValidationFailed,
)

PW = "correct horse battery"
CLIENT = ClientInfo("1.2.3.4", "pytest")


@pytest.fixture
def env():
    deps, store, clock = make_deps()
    svc = build_services(deps)
    svc.setup.execute("admin@example.com", PW, "Admin", CLIENT)
    admin = svc.login.execute("admin@example.com", PW, False, CLIENT).user
    ctx = svc.authenticate.execute(
        svc.login.execute("admin@example.com", PW, False, CLIENT).tokens.session_token
    )
    return svc, store, clock, admin, ctx


def test_setup_creates_admin_in_invite_mode_and_locks(env):
    svc, store, _, admin, _ = env
    assert admin.role is Role.ADMIN
    assert svc.get_mode.execute(None) is RegistrationMode.INVITE
    assert any(isinstance(e, UserRegistered) for e in store.events)
    with pytest.raises(ValidationFailed):  # second setup falls back to normal registration: invite mode
        svc.setup.execute("evil@example.com", PW, "Evil", CLIENT)
    assert store.users.keys() == {admin.id}


def test_login_failures_are_uniform_and_rate_limited(env):
    svc, store, clock, *_ = env
    for email in ["admin@example.com", "nobody@example.com"]:
        with pytest.raises(UnauthenticatedError) as e:
            svc.login.execute(email, "wrong password!!", False, CLIENT)
        assert e.value.detail == "E-Mail oder Passwort falsch"
    for _ in range(4):
        with pytest.raises(UnauthenticatedError):
            svc.login.execute("admin@example.com", "wrong password!!", False, ClientInfo("9.9.9.9", ""))
    with pytest.raises(RateLimitedError):  # 5 failures on the account, even with the right password
        svc.login.execute("admin@example.com", PW, False, ClientInfo("8.8.8.8", ""))
    clock.advance(minutes=16)
    svc.login.execute("admin@example.com", PW, False, ClientInfo("8.8.8.8", ""))
    assert "login_failed" in {a.type for a in store.audit}


def test_ip_rate_limit(env):
    svc, *_ = env
    for i in range(20):
        with pytest.raises(UnauthenticatedError):
            svc.login.execute(f"user{i}@example.com", "wrong password!!", False, CLIENT)
    with pytest.raises(RateLimitedError):
        svc.login.execute("another@example.com", "wrong password!!", False, CLIENT)


def test_refresh_rotation_and_reuse_revokes_family(env):
    svc, store, _, _admin, _ = env
    first = svc.login.execute("admin@example.com", PW, True, CLIENT).tokens
    second = svc.refresh.execute(first.refresh_token, CLIENT)
    assert second.refresh_token != first.refresh_token and second.persistent
    assert svc.authenticate.execute(first.session_token) is None  # rotated away
    assert svc.authenticate.execute(second.session_token) is not None
    with pytest.raises(UnauthenticatedError):  # the consumed token comes back: theft
        svc.refresh.execute(first.refresh_token, CLIENT)
    assert svc.authenticate.execute(second.session_token) is None
    with pytest.raises(UnauthenticatedError):
        svc.refresh.execute(second.refresh_token, CLIENT)
    assert "refresh_reuse" in {a.type for a in store.audit}


def test_registration_modes_and_single_use_invite(env):
    svc, store, _, _, ctx = env
    reg = lambda email, token=None: svc.register.execute(email, PW, "N", token, CLIENT)  # noqa: E731
    with pytest.raises(ValidationFailed) as e:
        reg("a@example.com")
    assert e.value.code == "invite_required"
    created = svc.create_invite.execute(ctx.actor, Role.MEMBER, None, 7, CLIENT)
    token = created.link.split("invite=")[1]
    assert store.invites[created.invite.id].token_hash != token  # only the hash is stored
    reg("a@example.com", token)
    assert svc.login.execute("a@example.com", PW, False, CLIENT).user.role is Role.MEMBER
    with pytest.raises(ValidationFailed):
        reg("b@example.com", token)  # single use
    svc.update_mode.execute(ctx.actor, RegistrationMode.CLOSED, CLIENT)
    token2 = svc.create_invite.execute(ctx.actor, Role.MEMBER, None, 7, CLIENT).link.split("invite=")[1]
    with pytest.raises(ValidationFailed) as e:
        reg("c@example.com", token2)  # closed blocks existing invites
    assert e.value.code == "registration_closed"
    svc.update_mode.execute(ctx.actor, RegistrationMode.OPEN, CLIENT)
    reg("c@example.com")


def test_register_existing_email_is_silent_and_expired_or_wrong_email_invites_fail(env):
    svc, store, clock, _, ctx = env
    token = svc.create_invite.execute(ctx.actor, Role.MEMBER, "only@example.com", 7, CLIENT).link.split("=")[
        1
    ]
    with pytest.raises(ValidationFailed):
        svc.register.execute("other@example.com", PW, "N", token, CLIENT)
    open_token = svc.create_invite.execute(ctx.actor, Role.MEMBER, None, 7, CLIENT).link.split("=")[1]
    svc.register.execute(
        "admin@example.com", PW, "N", open_token, CLIENT
    )  # existing email: no error, no user
    assert len(store.users) == 1
    clock.advance(days=8)
    with pytest.raises(ValidationFailed):
        svc.register.execute("only@example.com", PW, "N", token, CLIENT)


def test_admin_only_and_last_admin_guard(env):
    svc, _, _, admin, ctx = env
    svc.update_mode.execute(ctx.actor, RegistrationMode.OPEN, CLIENT)
    svc.register.execute("m@example.com", PW, "M", None, CLIENT)
    member_actor = svc.authenticate.execute(
        svc.login.execute("m@example.com", PW, False, CLIENT).tokens.session_token
    ).actor
    for call in (
        lambda: svc.list_users.execute(member_actor, 10, None),
        lambda: svc.create_invite.execute(member_actor, Role.MEMBER, None, 7, CLIENT),
        lambda: svc.list_audit.execute(member_actor, 10, None),
    ):
        with pytest.raises(NotFoundError):
            call()
    for kw in ({"role": Role.MEMBER, "is_active": None}, {"role": None, "is_active": False}):
        with pytest.raises(ConflictError) as e:
            svc.update_user.execute(ctx.actor, admin.id, client=CLIENT, **kw)
        assert e.value.code == "last_admin"


def test_deactivation_revokes_sessions_and_blocks_login(env):
    svc, store, _, _, ctx = env
    svc.update_mode.execute(ctx.actor, RegistrationMode.OPEN, CLIENT)
    svc.register.execute("m@example.com", PW, "M", None, CLIENT)
    tokens = svc.login.execute("m@example.com", PW, False, CLIENT).tokens
    member = next(u for u in store.users.values() if u.email == "m@example.com")
    svc.update_user.execute(ctx.actor, member.id, Role.ADMIN, False, CLIENT)
    assert svc.authenticate.execute(tokens.session_token) is None
    with pytest.raises(UnauthenticatedError):
        svc.login.execute("m@example.com", PW, False, CLIENT)
    assert any(isinstance(e, UserDeactivated) for e in store.events)
    assert {"role_change", "user_deactivated"} <= {a.type for a in store.audit}


def test_reset_link_is_single_use_and_ends_sessions(env):
    svc, _store, clock, admin, ctx = env
    tokens = svc.login.execute("admin@example.com", PW, False, CLIENT).tokens
    link = svc.create_reset_link.execute(ctx.actor, admin.id, CLIENT)
    token = link.link.split("token=")[1]
    assert link.invite.expires_at - clock.now() == timedelta(hours=1)
    svc.reset_password.execute(token, "a brand new passphrase", CLIENT)
    assert svc.authenticate.execute(tokens.session_token) is None
    with pytest.raises(ValidationFailed):
        svc.reset_password.execute(token, "yet another passphrase", CLIENT)
    svc.login.execute("admin@example.com", "a brand new passphrase", False, CLIENT)


def test_change_password_keeps_only_current_session(env):
    svc, *_ = env
    a = svc.login.execute("admin@example.com", PW, False, CLIENT).tokens
    b = svc.login.execute("admin@example.com", PW, False, CLIENT).tokens
    ctx_a = svc.authenticate.execute(a.session_token)
    with pytest.raises(ValidationFailed):
        svc.change_password.execute(ctx_a, "wrong current pw!", "a brand new passphrase", CLIENT)
    svc.change_password.execute(ctx_a, PW, "a brand new passphrase", CLIENT)
    assert svc.authenticate.execute(a.session_token) is not None
    assert svc.authenticate.execute(b.session_token) is None


def test_sessions_list_and_revoke(env):
    svc, *_ = env
    a = svc.login.execute("admin@example.com", PW, False, CLIENT).tokens
    ctx = svc.authenticate.execute(a.session_token)
    sessions = svc.list_sessions.execute(ctx)
    assert any(s.family_id == ctx.family_id for s in sessions)
    svc.revoke_session.execute(ctx, ctx.family_id)
    assert svc.authenticate.execute(a.session_token) is None
    with pytest.raises(NotFoundError):
        svc.revoke_session.execute(ctx, ctx.family_id.__class__(int=1))


def test_avatar_replaces_and_removes_the_old_file():
    deps, _, _ = make_deps()
    svc = build_services(deps)
    svc.setup.execute("admin@example.com", PW, "Admin", CLIENT)
    login = svc.login.execute("admin@example.com", PW, False, CLIENT)
    ctx = svc.authenticate.execute(login.tokens.session_token)
    first = svc.set_avatar.execute(ctx, b"one").avatar_key
    assert svc.get_avatar.execute(ctx.actor.id) == b"square:one"
    second = svc.set_avatar.execute(ctx, b"two").avatar_key
    assert svc.get_avatar.execute(ctx.actor.id, thumb=True) == b"thumb:two"
    assert second != first and len(deps.blobs.data) == 2  # type: ignore[attr-defined]
    assert svc.delete_avatar.execute(ctx).avatar_key is None
    assert not deps.blobs.data  # type: ignore[attr-defined]
    with pytest.raises(NotFoundError):
        svc.get_avatar.execute(ctx.actor.id)
    with pytest.raises(ValidationFailed):
        svc.set_avatar.execute(ctx, b"x" * (15 * 1024 * 1024 + 1))
