import { client } from './client';
import type { IngredientLine } from './recipes';

export type ParsedIngredient = Omit<IngredientLine, 'group'>;

export const ingredients = {
  parse: (lines: string[]) =>
    client.request<{ items: ParsedIngredient[] }>('/ingredients/parse', {
      method: 'POST',
      body: { lines }
    }),
  /** Catalogue names for what was typed, typos included. */
  suggest: async (typed: string) =>
    (
      await client.request<{ items: string[] }>('/ingredients/suggest', {
        query: { q: typed.slice(0, 100) }
      })
    ).items
};
