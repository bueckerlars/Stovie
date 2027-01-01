import type { RegistrationMode, Role, User } from './auth';
import { client } from './client';
import type { McpScope } from './tokens';

export type Page<T> = { items: T[]; next_cursor: string | null };

export type Invite = {
  id: string;
  role: Role;
  email: string | null;
  expires_at: string;
  used_at: string | null;
  revoked_at: string | null;
  created_at: string;
};
export type CreatedInvite = Invite & { link: string };
export type ResetLink = { link: string; expires_at: string };

export type AuditEntry = {
  id: string;
  type: string;
  user_id: string | null;
  ip: string;
  user_agent: string;
  details: Record<string, string>;
  created_at: string;
};

/** Uses of a model per month; `null`: unlimited, 0: blocked. */
export type AiUserUsage = {
  user_id: string;
  used: number;
  limit: number | null;
  has_own_limit: boolean;
};
export type AiLimits = { default_limit: number | null; users: AiUserUsage[]; resets_at: string };

const paged = (cursor?: string) => ({ limit: 100, cursor });

export const admin = {
  users: () => client.request<Page<User>>('/admin/users', { query: paged() }),
  updateUser: (id: string, patch: { role?: Role; is_active?: boolean }) =>
    client.request<User>(`/admin/users/${id}`, { method: 'PATCH', body: patch }),
  resetLink: (id: string) =>
    client.request<ResetLink>(`/admin/users/${id}/reset-link`, { method: 'POST' }),
  mcpCeiling: (id: string) => client.request<{ scopes: McpScope[] }>(`/admin/users/${id}/mcp`),
  setMcpCeiling: (id: string, scopes: McpScope[]) =>
    client.request<{ scopes: McpScope[] }>(`/admin/users/${id}/mcp`, {
      method: 'PUT',
      body: { scopes }
    }),
  aiLimits: () => client.request<AiLimits>('/admin/ai-limits'),
  setDefaultAiLimit: (default_limit: number | null) =>
    client.request<void>('/admin/ai-limits', { method: 'PUT', body: { default_limit } }),
  setAiLimit: (id: string, limit: number | null) =>
    client.request<void>(`/admin/ai-limits/users/${id}`, { method: 'PUT', body: { limit } }),
  /** Back to the default. */
  resetAiLimit: (id: string) =>
    client.request<void>(`/admin/ai-limits/users/${id}`, { method: 'DELETE' }),
  invites: () => client.request<Page<Invite>>('/admin/invites', { query: paged() }),
  createInvite: (body: { role: Role; email?: string; expires_in_days: number }) =>
    client.request<CreatedInvite>('/admin/invites', { method: 'POST', body }),
  revokeInvite: (id: string) => client.request<void>(`/admin/invites/${id}`, { method: 'DELETE' }),
  settings: () => client.request<{ registration_mode: RegistrationMode }>('/admin/settings'),
  updateSettings: (registration_mode: RegistrationMode) =>
    client.request<{ registration_mode: RegistrationMode }>('/admin/settings', {
      method: 'PATCH',
      body: { registration_mode }
    }),
  audit: (cursor?: string) =>
    client.request<Page<AuditEntry>>('/admin/audit', { query: paged(cursor) })
};
