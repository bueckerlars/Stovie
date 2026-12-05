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

export type StepImage = { id: string; url: string };

/** Ingredients picked by hand for a step: positions in `ingredients`, and whole groups. */
export type StepIngredients = { lines: number[]; groups: string[] };

export type Visibility = 'private' | 'public';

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
  /** One entry per step. */
  step_images: (StepImage | null)[];
  /** One entry per step, null = detected automatically. */
  step_ingredients?: (StepIngredients | null)[];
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
  visibility: Visibility;
  is_owner: boolean;
  created_by_name: string | null;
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
  visibility: Visibility;
  is_owner: boolean;
  created_by_name: string | null;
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

/** One stored version with its content (owner only). */
export type RecipeVersionContent = RecipeVersion & {
  /** Empty when no step has an image. */
  step_image_ids: (string | null)[];
} & Pick<
    Recipe,
    | 'description'
    | 'servings'
    | 'prep_min'
    | 'cook_min'
    | 'ingredients'
    | 'steps'
    | 'step_ingredients'
    | 'tags'
    | 'source_url'
    | 'source_text'
    | 'created_by_name'
  >;

export type RecipeSort =
  'created_desc' | 'created_asc' | 'title_asc' | 'title_desc' | 'viewed_desc' | 'viewed_asc';

export type RecipeScope = 'all' | 'mine';

export type RecipeQuery = {
  q?: string;
  tags?: string[];
  max_time?: number;
  favorite?: boolean;
  scope?: RecipeScope;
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
  /** Update only: image id per step. */
  step_images?: (string | null)[];
  step_ingredients?: (StepIngredients | null)[];
  tags: string[];
  source_url: string | null;
  source_text: string | null;
  note: string | null;
  origin?: string;
  /** Create only: the update payload does not accept it (use `setVisibility`). */
  visibility?: Visibility;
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
  update: (id: string, body: Partial<Omit<RecipeInput, 'visibility'>>) =>
    client.request<Recipe>(`/recipes/${id}`, { method: 'PATCH', body }),
  remove: (id: string) => client.request<void>(`/recipes/${id}`, { method: 'DELETE' }),
  duplicate: (id: string) => client.request<Recipe>(`/recipes/${id}/duplicate`, { method: 'POST' }),
  setVisibility: (id: string, visibility: Visibility) =>
    client.request<Recipe>(`/recipes/${id}/visibility`, { method: 'PUT', body: { visibility } }),
  setFavorite: (id: string, favorite: boolean) =>
    client.request<{ id: string; is_favorite: boolean }>(`/recipes/${id}/favorite`, {
      method: 'PUT',
      body: { favorite }
    }),
  versions: (id: string) => client.request<Page<RecipeVersion>>(`/recipes/${id}/versions`),
  version: (id: string, versionId: string) =>
    client.request<RecipeVersionContent>(`/recipes/${id}/versions/${versionId}`),
  restore: (id: string, versionId: string) =>
    client.request<Recipe>(`/recipes/${id}/versions/${versionId}/restore`, { method: 'POST' }),
  addImage: (id: string, file: Blob, name = 'bild.jpg') => {
    const form = new FormData();
    form.append('file', file, name);
    return client.request<RecipeImage>(`/recipes/${id}/images`, { method: 'POST', body: form });
  },
  addStepImage: (id: string, file: Blob, name = 'bild.jpg') => {
    const form = new FormData();
    form.append('file', file, name);
    return client.request<StepImage>(`/recipes/${id}/step-images`, { method: 'POST', body: form });
  },
  removeImage: (id: string, imageId: string) =>
    client.request<void>(`/recipes/${id}/images/${imageId}`, { method: 'DELETE' }),
  reorderImages: (id: string, order: string[]) =>
    client.request<RecipeImage[]>(`/recipes/${id}/images`, { method: 'PATCH', body: { order } }),
  tags: () => client.request<Page<{ name: string; count: number }>>('/tags')
};
