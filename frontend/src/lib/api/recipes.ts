import { client } from './client';
import type { Page } from './admin';

export type IngredientLine = {
  raw_text: string;
  quantity: number | null;
  quantity_max: number | null;
  unit: string | null;
  name: string;
  note: string | null;
  group: string | null;
};

export type ScaledLine = {
  display: string;
  quantity: string;
  unit: string | null;
  name: string;
  note: string | null;
  group: string | null;
};

export type RecipeImage = {
  id: string;
  url: string;
  width: number;
  height: number;
  position: number;
};

export type Recipe = {
  id: string;
  title: string;
  description: string | null;
  servings: number | null;
  prep_min: number | null;
  cook_min: number | null;
  ingredients: IngredientLine[];
  scaled_ingredients: ScaledLine[] | null;
  steps: string[];
  tags: string[];
  source_url: string | null;
  source_text: string | null;
  note: string | null;
  origin: string;
  is_favorite: boolean;
  created_at: string;
  last_viewed_at: string | null;
  version_id: string;
  version_no: number;
  images: RecipeImage[];
};

export type RecipeListItem = {
  id: string;
  title: string;
  description: string | null;
  servings: number | null;
  prep_min: number | null;
  cook_min: number | null;
  tags: string[];
  is_favorite: boolean;
  created_at: string;
  cover_image_url: string | null;
};

export type RecipeVersion = {
  id: string;
  version_no: number;
  title: string;
  created_at: string;
  editor_name: string | null;
  change_summary: string | null;
  is_current: boolean;
};

export type RecipeSort = 'created_desc' | 'title_asc' | 'viewed_desc';

export type RecipeQuery = {
  q?: string;
  tags?: string[];
  max_time?: number;
  favorite?: boolean;
  sort?: RecipeSort;
  limit?: number;
  cursor?: string;
};

/** Writable recipe fields (POST body; PATCH takes any subset plus `change_summary`). */
export type RecipeInput = {
  title: string;
  description: string | null;
  servings: number | null;
  prep_min: number | null;
  cook_min: number | null;
  ingredients: Partial<IngredientLine>[];
  steps: string[];
  tags: string[];
  source_url: string | null;
  source_text: string | null;
  note: string | null;
  origin?: string;
  change_summary?: string | null;
};

export const recipes = {
  list: ({ tags, ...query }: RecipeQuery = {}) => {
    const params = new URLSearchParams();
    for (const [key, value] of Object.entries(query)) {
      if (value !== undefined && value !== '') params.set(key, String(value));
    }
    for (const tag of tags ?? []) params.append('tags', tag);
    const qs = params.toString();
    return client.request<Page<RecipeListItem>>(`/recipes${qs ? `?${qs}` : ''}`);
  },
  get: (id: string, servings?: number) =>
    client.request<Recipe>(`/recipes/${id}`, { query: { servings } }),
  create: (body: RecipeInput) => client.request<Recipe>('/recipes', { method: 'POST', body }),
  update: (id: string, body: Partial<RecipeInput>) =>
    client.request<Recipe>(`/recipes/${id}`, { method: 'PATCH', body }),
  remove: (id: string) => client.request<void>(`/recipes/${id}`, { method: 'DELETE' }),
  duplicate: (id: string) => client.request<Recipe>(`/recipes/${id}/duplicate`, { method: 'POST' }),
  setFavorite: (id: string, favorite: boolean) =>
    client.request<{ id: string; is_favorite: boolean }>(`/recipes/${id}/favorite`, {
      method: 'PUT',
      body: { favorite }
    }),
  versions: (id: string) => client.request<Page<RecipeVersion>>(`/recipes/${id}/versions`),
  restore: (id: string, versionId: string) =>
    client.request<Recipe>(`/recipes/${id}/versions/${versionId}/restore`, { method: 'POST' }),
  addImage: (id: string, file: Blob, name = 'bild.jpg') => {
    const form = new FormData();
    form.append('file', file, name);
    return client.request<RecipeImage>(`/recipes/${id}/images`, { method: 'POST', body: form });
  },
  removeImage: (id: string, imageId: string) =>
    client.request<void>(`/recipes/${id}/images/${imageId}`, { method: 'DELETE' }),
  reorderImages: (id: string, order: string[]) =>
    client.request<RecipeImage[]>(`/recipes/${id}/images`, { method: 'PATCH', body: { order } }),
  tags: () => client.request<Page<{ name: string; count: number }>>('/tags')
};
