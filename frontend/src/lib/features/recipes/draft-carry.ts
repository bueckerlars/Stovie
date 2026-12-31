import type { Visibility } from '$lib/api';
import type { FormValues, ImageItem } from './form-model';

/** What the form knows and the server does not, kept while the model writes another draft. */
export type CarriedDraft = {
  /** The job shown now and the one that takes its place. */
  from: string;
  to: string;
  /** Same dish, changed: its photos still fit. */
  refined: boolean;
  values: FormValues;
  pending: (ImageItem & { blob: Blob })[];
  visibility: Visibility;
};

let carried: CarriedDraft | null = null;

export const carryDraft = (draft: CarriedDraft) => {
  carried = draft;
};

/** Once, for the new job or, if that failed, for the old one again. */
export function takeCarried(id: string): CarriedDraft | null {
  if (carried?.from !== id && carried?.to !== id) return null; // another import, opened meanwhile
  const draft = carried;
  carried = null;
  return draft;
}
