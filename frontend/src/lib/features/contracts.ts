import type { ImportResult } from '$lib/api';

/**
 * Hand-over from a feature that produced a recipe draft (link import) to the new-recipe form.
 * Features never import each other, so this shared contract is the only coupling.
 * Module wide on purpose: a reload of /recipes/new starts with an empty form.
 */
let pending: ImportResult | null = null;

export function handOverImport(result: ImportResult) {
  pending = result;
}

/** Returns the handed-over import once, then forgets it. */
export function takeImport(): ImportResult | null {
  const result = pending;
  pending = null;
  return result;
}
