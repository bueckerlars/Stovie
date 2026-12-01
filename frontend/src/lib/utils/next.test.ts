import { describe, expect, it } from 'vitest';
import { safeNext } from './next';

describe('safeNext', () => {
  it('keeps same-origin paths with query', () => {
    expect(safeNext('/s/abc')).toBe('/s/abc');
    expect(safeNext('/s/abc?servings=6')).toBe('/s/abc?servings=6');
    expect(safeNext('/')).toBe('/');
  });
  it.each([
    null,
    undefined,
    '',
    'recipes',
    '//evil.example',
    '/\\evil.example',
    '/\t/evil.example',
    'https://evil.example',
    'javascript:alert(1)',
    ' /s/abc'
  ])('rejects %j', (value) => {
    expect(safeNext(value)).toBeNull();
  });
});
