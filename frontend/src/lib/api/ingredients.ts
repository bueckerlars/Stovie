import { client } from './client';
import type { IngredientLine } from './recipes';

export type ParsedIngredient = Omit<IngredientLine, 'group'>;

export const ingredients = {
  parse: (lines: string[]) =>
    client.request<{ items: ParsedIngredient[] }>('/ingredients/parse', {
      method: 'POST',
      body: { lines }
    })
};
