import { client } from './client';

/** Capability id -> enabled, from `GET /api/v1/system/capabilities`. */
export type Capabilities = Record<string, boolean>;

export const system = {
  capabilities: () =>
    client
      .request<{ capabilities: Capabilities }>('/system/capabilities')
      .then((body) => body.capabilities)
};
