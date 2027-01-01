# ADR-0029: Passkeys beside the password

- Status: accepted
- Date: 2027-01-01

## Decision

- A passkey is a second way to log in. Every account keeps its password; setup, registration and reset do not change. Accounts without a password were rejected for now: there is no mail server, so the password is the way back after losing a device.
- Login asks for no email: a button, and suggestions in the email field. The server names no account and so reveals none. Sessions are the ones of [ADR-0007](0007-auth.md).
- The device must verify the user (fingerprint, face or PIN), because the passkey replaces the whole password. Security keys without a PIN do not work.
- Adding a passkey needs the current password, so a stolen session cannot leave one behind. Removing one does not. At most 20 per account.
- The admin's reset link deletes all passkeys of the account. Changing the password keeps them.
- Passkeys belong to the host of `APP_BASE_URL`; there is no extra setting. Without HTTPS and a domain (or `localhost`) `GET /auth/status` reports `passkeys: false` and the UI hides them.
- `webauthn` (py_webauthn) checks the signatures. The frontend uses the browser API directly.

## Context and consequences

- After a move to another domain all passkeys are useless and must be added again.
- Challenges are stored as hashes, work once and for 5 minutes. A challenge for a login cannot add a passkey.
- A signature counter that does not grow is refused and audited as `login_failed` with `reason: sign_count`. Synced passkeys report 0 and are not affected.
- Admins see passkey events in the audit log but not other people's passkeys.
- A locked account keeps its passkeys but cannot use them.
- Browsers without `PublicKeyCredential.parseRequestOptionsFromJSON` see no passkey button.
