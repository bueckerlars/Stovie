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

export const me = {
  get: () => client.request<User>('/me'),
  update: (display_name: string) =>
    client.request<User>('/me', { method: 'PATCH', body: { display_name } }),
  changePassword: (body: { current_password: string; new_password: string }) =>
    client.request<void>('/me/password', { method: 'POST', body }),
  sessions: () => client.request<DeviceSession[]>('/me/sessions'),
  revokeSession: (id: string) => client.request<void>(`/me/sessions/${id}`, { method: 'DELETE' })
};
