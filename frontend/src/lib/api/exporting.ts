import { API_BASE } from './client';

/** Download URLs: plain GET with the session cookie, the browser saves the attachment. */
export const exporting = {
  one: (id: string, format: 'jsonld' | 'md') => `${API_BASE}/export/${id}?format=${format}`,
  all: () => `${API_BASE}/export/all`
};
