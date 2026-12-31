import { client } from './client';

export type BringList = { id: string; name: string };
export type BringAccount = { email: string; password: string };
export type BringConnection = {
  connected: boolean;
  email: string | null;
  list: BringList | null;
};

export type ShoppingLine = {
  quantity: string;
  unit: string | null;
  name: string;
  note: string | null;
};
export type ShoppingItem = {
  article: string;
  specification: string;
  staple: boolean;
  /** Indexes of the lines it stands for. */
  lines: number[];
};

const PATH = '/integrations/bring';

export const shopping = {
  connection: () => client.request<BringConnection>(PATH),
  /** Logs in without storing anything. */
  test: async (account: BringAccount) =>
    (
      await client.request<{ items: BringList[] }>(`${PATH}/test`, {
        method: 'POST',
        body: account
      })
    ).items,
  lists: async () => (await client.request<{ items: BringList[] }>(`${PATH}/lists`)).items,
  /** Without `account` only the target list changes. */
  connect: (listId: string, account?: BringAccount) =>
    client.request<BringConnection>(PATH, { method: 'PUT', body: { list_id: listId, ...account } }),
  disconnect: () => client.request<void>(PATH, { method: 'DELETE' }),
  preview: async (lines: ShoppingLine[]) =>
    (
      await client.request<{ items: ShoppingItem[] }>('/shopping/preview', {
        method: 'POST',
        body: { lines }
      })
    ).items,
  /** Adds the items to the user's list and returns that list. */
  send: (items: Pick<ShoppingItem, 'article' | 'specification'>[]) =>
    client.request<BringList>('/shopping/send', { method: 'POST', body: { items } })
};
