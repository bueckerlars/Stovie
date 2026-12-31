import type { ImportJob, ImportStatus } from '$lib/api';

const SOURCE: Record<Exclude<ImportJob['source_type'], 'generate'>, string> = {
  url: 'Link',
  text: 'Text',
  image: 'Fotos',
  pdf: 'PDF'
};

const STATUS: Record<ImportStatus, string> = {
  queued: 'Wartet auf den Import …',
  extracting: 'Rezept wird gelesen …',
  review: 'Bereit zum Prüfen',
  done: 'Gespeichert',
  failed: 'Fehlgeschlagen'
};

export const jobLabel = (job: ImportJob) =>
  job.title ??
  (job.source_type === 'generate' ? 'KI-Rezept' : `Import aus ${SOURCE[job.source_type]}`);

export function statusLabel(job: ImportJob) {
  if (job.source_type === 'generate') {
    if (job.status === 'queued') return 'Wartet auf die KI …';
    if (job.status === 'extracting') return 'Rezept wird erfunden …';
  }
  return STATUS[job.status];
}

export const newRecipeHref = (id: string) => `/recipes/new?import=${id}`;
