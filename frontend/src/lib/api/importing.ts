import { client } from './client';
import { toApiError } from './errors';
import type { RecipeInput } from './recipes';

export type ImportStatus = 'queued' | 'extracting' | 'review' | 'done' | 'failed';
export type ImportSourceType = 'url' | 'text' | 'image' | 'pdf';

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
  draft: RecipeInput | null;
  image_url: string | null;
  /** Id of the recipe that already has this source URL. */
  duplicate_of: string | null;
};

export type ImportInput = { url: string } | { text: string } | { files: Blob[] };

export const importing = {
  /** Queues the import; the worker extracts it. Poll `job` for the result. */
  submit: (input: ImportInput) => {
    const form = new FormData();
    if ('url' in input) form.append('url', input.url);
    else if ('text' in input) form.append('text', input.text);
    else input.files.forEach((file, i) => form.append('files', file, `datei-${i + 1}`));
    return client.request<ImportJobDetail>('/imports', { method: 'POST', body: form });
  },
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
  sourceText: async (url: string) => {
    const response = await fetch(url, { credentials: 'include' });
    if (!response.ok) throw await toApiError(response);
    return response.text();
  }
};
