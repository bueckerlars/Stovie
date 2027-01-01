import { beforeEach, describe, expect, it, vi } from 'vitest';
import { api, type AuthStatus } from '$lib/api';
import { loadSession, session } from './session.svelte';

vi.mock('$app/navigation', () => ({ goto: vi.fn() }));

const user = { id: '1', display_name: 'Anna' } as AuthStatus['user'];
const status = (u: AuthStatus['user']): AuthStatus => ({
  setup_required: false,
  registration_mode: 'invite',
  user: u,
  passkeys: false
});

describe('loadSession', () => {
  beforeEach(() => vi.restoreAllMocks());

  it('renews an expired session with the refresh cookie before giving up', async () => {
    const get = vi.spyOn(api.auth, 'status');
    get.mockResolvedValueOnce(status(null)).mockResolvedValueOnce(status(user));
    const refresh = vi.spyOn(api.auth, 'refresh').mockResolvedValue(undefined);
    await loadSession(true);
    expect(refresh).toHaveBeenCalledOnce();
    expect(session.user).toEqual(user);
  });

  it('stays logged out when the refresh fails', async () => {
    vi.spyOn(api.auth, 'status').mockResolvedValue(status(null));
    vi.spyOn(api.auth, 'refresh').mockRejectedValue(new Error('401'));
    await loadSession(true);
    expect(session.user).toBeNull();
  });

  it('does not refresh when the session is still valid', async () => {
    vi.spyOn(api.auth, 'status').mockResolvedValue(status(user));
    const refresh = vi.spyOn(api.auth, 'refresh');
    await loadSession(true);
    expect(refresh).not.toHaveBeenCalled();
  });
});
