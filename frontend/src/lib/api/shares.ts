import type { StepIngredients } from './recipes';
import { client } from './client';
import type { IngredientLine, ScaledLine } from './recipes';

export type ShareKind = 'internal' | 'public';

export type Share = {
  id: string;
  recipe_id: string;
  slug: string;
  kind: ShareKind;
  label: string | null;
  url: string;
  created_at: string;
  created_by_name: string | null;
  expires_at: string | null;
  revoked_at: string | null;
};

export type ShareInput = {
  kind: ShareKind;
  slug?: string | null;
  label?: string | null;
  expires_at?: string | null;
};

/** What a link shows: no version, favourite or history data, and no id/note for anonymous viewers. */
export type SharedRecipe = {
  id: string | null;
  title: string;
  description: string | null;
  servings: number | null;
  prep_min: number | null;
  cook_min: number | null;
  ingredients: IngredientLine[];
  scaled_ingredients: ScaledLine[] | null;
  steps: string[];
  step_images: ({ id: string; url: string } | null)[];
  step_ingredients?: (StepIngredients | null)[];
  tags: string[];
  source_url: string | null;
  source_text: string | null;
  note: string | null;
  images: { id: string; url: string; width: number; height: number }[];
};

export type SharedView = {
  kind: ShareKind;
  logged_in: boolean;
  recipe: SharedRecipe;
};

export const shares = {
  list: (recipeId: string) => client.request<{ items: Share[] }>(`/recipes/${recipeId}/shares`),
  create: (recipeId: string, body: ShareInput) =>
    client.request<Share>(`/recipes/${recipeId}/shares`, { method: 'POST', body }),
  update: (
    recipeId: string,
    shareId: string,
    body: Partial<Pick<ShareInput, 'label' | 'expires_at'>>
  ) => client.request<Share>(`/recipes/${recipeId}/shares/${shareId}`, { method: 'PATCH', body }),
  revoke: (recipeId: string, shareId: string) =>
    client.request<void>(`/recipes/${recipeId}/shares/${shareId}`, { method: 'DELETE' }),
  view: (slug: string, servings?: number) =>
    client.request<SharedView>(`/shares/${encodeURIComponent(slug)}`, { query: { servings } })
};
