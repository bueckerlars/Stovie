import { API_BASE, client } from './client';
import type { RecipeInput } from './recipes';

export type ImportStatus = 'queued' | 'extracting' | 'review' | 'done' | 'failed';
export type ImportSourceType = 'url' | 'text' | 'image' | 'pdf' | 'generate';

export type GenerateRequest = {
  ingredients: string[];
  cuisine: string;
  max_minutes: number | null;
  servings: number | null;
  diet: '' | 'vegetarisch' | 'vegan';
  /** How many ingredients may be bought in addition. */
  extra_items: number;
  /** Proposals already seen, at most 5. */
  avoid_titles: string[];
};

export type ImportJob = {
  id: string;
  source_type: ImportSourceType;
  status: ImportStatus;
  /** German message for the UI. */
  error: { code: string; detail: string } | null;
  /** Of the draft, once in review. */
  title: string | null;
  recipe_id: string | null;
  created_at: string;
  updated_at: string;
};

/** A kept original: the link itself (`kind: 'url'`) or where to fetch the file. */
export type ImportSource = {
  id: string;
  kind: 'url' | 'text' | 'image' | 'pdf' | 'page';
  mime: string | null;
  page_no: number | null;
  url: string;
};

export type ImportJobDetail = ImportJob & {
  sources: ImportSource[];
  /** What a generated recipe was asked for. */
  request: GenerateRequest | null;
  /** The draft that stays until this one is ready. */
  replaces: string | null;
  draft: RecipeInput | null;
  image_url: string | null;
  /** Id of the recipe that already has this source URL. */
  duplicate_of: string | null;
};

export type ImportInput = { url: string } | { text: string } | { files: Blob[] };

const sourceFile = (url: string) => client.fetchOk(url.replace(API_BASE, ''));

/** The own uses of a model this month; `limit` null: unlimited, 0: blocked. */
export type AiUsage = { used: number; limit: number | null; resets_at: string };

export const importing = {
  aiUsage: () => client.request<AiUsage>('/ai/usage'),
  /** Queues the import; the worker extracts it. Poll `job` for the result. */
  submit: (input: ImportInput) => {
    const form = new FormData();
    if ('url' in input) form.append('url', input.url);
    else if ('text' in input) form.append('text', input.text);
    else input.files.forEach((file, i) => form.append('files', file, `datei-${i + 1}`));
    return client.request<ImportJobDetail>('/imports', { method: 'POST', body: form });
  },
  /** Queues a recipe for the model to invent; a job like an import. `replaces`: a draft that goes once it is ready. */
  generate: (body: GenerateRequest & { replaces?: string }) =>
    client.request<ImportJobDetail>('/ai/generate', { method: 'POST', body }),
  /** Changes a generated draft in a new job, which takes the place of `id` once it is ready. */
  refine: (id: string, draft: RecipeInput, wish: string) =>
    client.request<ImportJobDetail>('/ai/refine', {
      method: 'POST',
      body: { import_job_id: id, draft, wish }
    }),
  job: (id: string) => client.request<ImportJobDetail>(`/imports/${id}`),
  /** Own imports not saved yet, newest first. */
  openJobs: () => client.request<ImportJob[]>('/imports'),
  /** `keepImage`: adopt the page image of a link import. */
  confirm: (id: string, draft: RecipeInput, keepImage = true) =>
    client.request<{ id: string; image_error?: string | null }>(`/imports/${id}/confirm`, {
      method: 'POST',
      body: { draft, keep_image: keepImage }
    }),
  retry: (id: string) => client.request<ImportJob>(`/imports/${id}/retry`, { method: 'POST' }),
  discard: (id: string) => client.request<void>(`/imports/${id}`, { method: 'DELETE' }),
  recipeSources: (recipeId: string) =>
    client.request<ImportSource[]>('/imports/sources', { query: { recipe_id: recipeId } }),
  /** The kept text of a text import (`source.url`). */
  sourceText: async (url: string) => (await sourceFile(url)).text(),
  /** A kept file (`source.url`). */
  sourceBlob: async (url: string) => (await sourceFile(url)).blob()
};
