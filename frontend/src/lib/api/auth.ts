import { client } from './client';

export type Role = 'admin' | 'member';
export type RegistrationMode = 'open' | 'invite' | 'closed';

export type User = {
  id: string;
  email: string;
  display_name: string;
  /** The profile picture; changes with it. */
  avatar_url: string | null;
  /** For small avatars. */
  avatar_thumb_url: string | null;
  role: Role;
  is_active: boolean;
  created_at: string;
  last_login_at: string | null;
};

export type AuthStatus = {
  setup_required: boolean;
  registration_mode: RegistrationMode;
  user: User | null;
  /** This instance can use passkeys (HTTPS with a domain, or localhost). */
  passkeys: boolean;
};

export type Credentials = { email: string; password: string; display_name: string };

export const auth = {
  status: () => client.request<AuthStatus>('/auth/status'),
  refresh: () => client.request<void>('/auth/refresh', { method: 'POST' }),
  setup: (body: Credentials) =>
    client.request<{ ok: boolean }>('/auth/setup', { method: 'POST', body }),
  register: (body: Credentials & { invite_token?: string }) =>
    client.request<{ ok: boolean }>('/auth/register', { method: 'POST', body }),
  login: (body: { email: string; password: string; remember_me: boolean }) =>
    client.request<User>('/auth/login', { method: 'POST', body }),
  passkeyOptions: () =>
    client.request<PublicKeyCredentialRequestOptionsJSON>('/auth/passkey/options', {
      method: 'POST'
    }),
  passkeyLogin: (body: { credential: unknown; remember_me: boolean }) =>
    client.request<User>('/auth/passkey/login', { method: 'POST', body }),
  logout: () => client.request<void>('/auth/logout', { method: 'POST' }),
  logoutAll: () => client.request<void>('/auth/logout-all', { method: 'POST' }),
  reset: (body: { reset_token: string; new_password: string }) =>
    client.request<void>('/auth/reset', { method: 'POST', body })
};
