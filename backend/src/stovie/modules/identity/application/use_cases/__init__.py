"""All identity use cases, built once from the shared dependencies."""

from __future__ import annotations

from dataclasses import dataclass

from stovie.modules.identity.application.use_cases import admin, auth, passkeys, profile, tokens
from stovie.modules.identity.application.use_cases.common import Deps


@dataclass(frozen=True)
class IdentityServices:
    register: auth.Register
    set_avatar: profile.SetAvatar
    delete_avatar: profile.DeleteAvatar
    get_avatar: profile.GetAvatar
    setup: auth.Setup
    login: auth.Login
    refresh: auth.Refresh
    authenticate: auth.Authenticate
    logout: auth.Logout
    logout_all: auth.LogoutAll
    reset_password: auth.ResetPassword
    status: auth.GetStatus
    get_me: profile.GetMe
    update_profile: profile.UpdateProfile
    change_password: profile.ChangePassword
    list_sessions: profile.ListSessions
    revoke_session: profile.RevokeSession
    list_users: admin.ListUsers
    update_user: admin.UpdateUser
    create_reset_link: admin.CreateResetLink
    create_invite: admin.CreateInvite
    list_invites: admin.ListInvites
    revoke_invite: admin.RevokeInvite
    get_mode: admin.GetRegistrationMode
    update_mode: admin.UpdateRegistrationMode
    list_audit: admin.ListAudit
    api_tokens: tokens.ApiTokens
    passkeys: passkeys.Passkeys


def build_services(d: Deps) -> IdentityServices:
    register, authenticate = auth.Register(d), auth.Authenticate(d)
    return IdentityServices(
        register=register,
        set_avatar=profile.SetAvatar(d),
        delete_avatar=profile.DeleteAvatar(d),
        get_avatar=profile.GetAvatar(d),
        setup=auth.Setup(d, register),
        login=auth.Login(d),
        refresh=auth.Refresh(d),
        authenticate=authenticate,
        logout=auth.Logout(d),
        logout_all=auth.LogoutAll(d),
        reset_password=auth.ResetPassword(d),
        status=auth.GetStatus(d, authenticate),
        get_me=profile.GetMe(d),
        update_profile=profile.UpdateProfile(d),
        change_password=profile.ChangePassword(d),
        list_sessions=profile.ListSessions(d),
        revoke_session=profile.RevokeSession(d),
        list_users=admin.ListUsers(d),
        update_user=admin.UpdateUser(d),
        create_reset_link=admin.CreateResetLink(d),
        create_invite=admin.CreateInvite(d),
        list_invites=admin.ListInvites(d),
        revoke_invite=admin.RevokeInvite(d),
        get_mode=admin.GetRegistrationMode(d),
        update_mode=admin.UpdateRegistrationMode(d),
        list_audit=admin.ListAudit(d),
        api_tokens=tokens.ApiTokens(d),
        passkeys=passkeys.Passkeys(d),
    )
