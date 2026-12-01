import { expect, it } from 'vitest';
import type { ImportResult } from '$lib/api';
import { handOverImport, takeImport } from './contracts';

it('hands an import over exactly once', () => {
  const result = { draft: {}, image_url: null, duplicate_of: null } as unknown as ImportResult;
  handOverImport(result);
  expect(takeImport()).toBe(result);
  expect(takeImport()).toBeNull();
});
