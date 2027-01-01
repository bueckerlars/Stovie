import { goto } from '$app/navigation';
import { resolve } from '$app/paths';
import { api, setUnauthorizedHandler, type AuthStatus, type User } from '$lib/api';

/** Reactive session, filled from `GET /auth/status` by the root layout. */
export const session = $state<{
  loaded: boolean;
  setupRequired: boolean;
  registrationMode: AuthStatus['registration_mode'];
  user: User | null;
  passkeys: boolean;
}>({
  loaded: false,
  setupRequired: false,
  registrationMode: 'invite',
  user: null,
  passkeys: false
});

export function applyStatus(status: AuthStatus) {
  session.setupRequired = status.setup_required;
  session.registrationMode = status.registration_mode;
  session.user = status.user;
  session.passkeys = status.passkeys;
  session.loaded = true;
}

/** Fetches the status once, later calls reuse it. Pass `force` after setup, login or logout. */
export async function loadSession(force = false): Promise<void> {
  if (session.loaded && !force) return;
  let status = await api.auth.status();
  // The session cookie lives 15 min, the refresh cookie days: renew once before treating the user as logged out.
  if (!status.user && !status.setup_required) {
    const renewed = await api.auth.refresh().then(
      () => true,
      () => false
    );
    if (renewed) status = await api.auth.status();
  }
  applyStatus(status);
}

export async function logout(everywhere = false) {
  await (everywhere ? api.auth.logoutAll() : api.auth.logout()).catch(() => undefined);
  session.user = null;
  await goto(resolve('/login'));
}

// Refresh failed on some request: the session is gone, back to the login page.
setUnauthorizedHandler(() => {
  if (!session.user) return;
  session.user = null;
  void goto(resolve('/login'));
});
