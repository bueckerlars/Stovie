import { client } from './client';

/** Token scopes; `imports:create` is not MCP but `POST /imports` (iOS Shortcut), outside the ceiling. */
export type McpScope =
  | 'mcp:read'
  | 'mcp:create'
  | 'mcp:update'
  | 'mcp:delete'
  | 'mcp:share'
  | 'mcp:import'
  | 'imports:create';

export type ApiToken = {
  id: string;
  name: string;
  scopes: McpScope[];
  created_at: string;
  expires_at: string | null;
  last_used_at: string | null;
};

export type ApiTokenList = {
  items: ApiToken[];
  /** The admin's ceiling for this user. */
  allowed_scopes: McpScope[];
  endpoint: string;
};

export const tokens = {
  list: () => client.request<ApiTokenList>('/me/tokens'),
  create: (body: { name: string; scopes: McpScope[]; expires_in_days: number | null }) =>
    client.request<ApiToken & { token: string }>('/me/tokens', { method: 'POST', body }),
  update: (id: string, scopes: McpScope[]) =>
    client.request<ApiToken>(`/me/tokens/${id}`, { method: 'PATCH', body: { scopes } }),
  revoke: (id: string) => client.request<void>(`/me/tokens/${id}`, { method: 'DELETE' })
};
