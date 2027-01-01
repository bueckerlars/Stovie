import type { User } from './auth';
import { client } from './client';

export type DeviceSession = {
  /** Login (token family id), pass it to `revokeSession`. */
  id: string;
  user_agent: string;
  ip: string;
  last_used_at: string;
  current: boolean;
};

export type Passkey = {
  id: string;
  name: string;
  created_at: string;
  last_used_at: string | null;
};

export const me = {
  get: () => client.request<User>('/me'),
  update: (display_name: string) =>
    client.request<User>('/me', { method: 'PATCH', body: { display_name } }),
  setAvatar: (picture: Blob) => {
    const form = new FormData();
    form.append('file', picture, 'profilbild');
    return client.request<User>('/me/avatar', { method: 'PUT', body: form });
  },
  deleteAvatar: () => client.request<User>('/me/avatar', { method: 'DELETE' }),
  changePassword: (body: { current_password: string; new_password: string }) =>
    client.request<void>('/me/password', { method: 'POST', body }),
  sessions: () => client.request<DeviceSession[]>('/me/sessions'),
  revokeSession: (id: string) => client.request<void>(`/me/sessions/${id}`, { method: 'DELETE' }),
  passkeys: () => client.request<Passkey[]>('/me/passkeys'),
  passkeyOptions: (current_password: string) =>
    client.request<PublicKeyCredentialCreationOptionsJSON>('/me/passkeys/options', {
      method: 'POST',
      body: { current_password }
    }),
  addPasskey: (body: { name: string; credential: unknown }) =>
    client.request<Passkey>('/me/passkeys', { method: 'POST', body }),
  deletePasskey: (id: string) => client.request<void>(`/me/passkeys/${id}`, { method: 'DELETE' })
};
