import { client } from './client';
import type { RecipeListItem, RecipeScope } from './recipes';

export type PantrySearch = {
  ingredients: string[];
  tags?: string[];
  max_time?: number | null;
  favorite?: boolean | null;
  scope?: RecipeScope;
};

export type PantryHit = {
  recipe: Pick<
    RecipeListItem,
    'id' | 'title' | 'prep_min' | 'cook_min' | 'cover_image_url' | 'is_owner' | 'created_by_name'
  >;
  /** Of `need` ingredients, without staples and optional ones. */
  have: number;
  need: number;
  missing: string[];
};

export type PantrySubstitute = { recipe_id: string; missing: string; substitute: string };

export type IngredientMapping = {
  name: string;
  /** Lines in the user's own recipes. */
  count: number;
  catalog_name: string | null;
  /** null: nobody has looked at the name yet. */
  source: 'catalog' | 'model' | 'user' | null;
};

export const discovery = {
  /** Ranked by coverage. With `substitutes_id`, poll `substitutes`. */
  search: (body: PantrySearch) =>
    client.request<{ items: PantryHit[]; substitutes_id: string | null }>(
      '/search/by-ingredients',
      { method: 'POST', body }
    ),
  substitutes: (id: string) =>
    client.request<{
      status: 'queued' | 'running' | 'done' | 'failed';
      items: PantrySubstitute[];
    }>(`/search/substitutes/${id}`),
  mappings: async () =>
    (await client.request<{ items: IngredientMapping[] }>('/ingredients/mappings')).items,
  /** `catalogName` null: no catalogue entry. */
  correct: (name: string, catalogName: string | null) =>
    client.request<IngredientMapping>('/ingredients/mappings', {
      method: 'PUT',
      body: { name, catalog_name: catalogName }
    })
};
