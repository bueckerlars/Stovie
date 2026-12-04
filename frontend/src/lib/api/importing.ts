import { client } from './client';
import type { RecipeInput } from './recipes';

export type ImportResult = {
  draft: RecipeInput;
  image_url: string | null;
  /** Id of the recipe that already has this source URL. */
  duplicate_of: string | null;
};

export const importing = {
  fromUrl: (url: string) =>
    client.request<ImportResult>('/import/url', { method: 'POST', body: { url } }),
  fromText: (text: string) =>
    client.request<ImportResult>('/import/text', { method: 'POST', body: { text } }),
  save: (draft: RecipeInput, image_url: string | null) =>
    client.request<{ id: string; image_error?: string | null }>('/import/save', {
      method: 'POST',
      body: { draft, image_url }
    })
};
