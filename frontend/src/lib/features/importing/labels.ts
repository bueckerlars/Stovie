import type { ImportJob, ImportStatus } from '$lib/api';

const SOURCE: Record<ImportJob['source_type'], string> = {
  url: 'Link',
  text: 'Text',
  image: 'Fotos',
  pdf: 'PDF'
};

export const STATUS: Record<ImportStatus, string> = {
  queued: 'Wartet auf den Import …',
  extracting: 'Rezept wird gelesen …',
  review: 'Bereit zum Prüfen',
  done: 'Gespeichert',
  failed: 'Fehlgeschlagen'
};

export const jobLabel = (job: ImportJob) => job.title ?? `Import aus ${SOURCE[job.source_type]}`;

export const newRecipeHref = (id: string) => `/recipes/new?import=${id}`;
