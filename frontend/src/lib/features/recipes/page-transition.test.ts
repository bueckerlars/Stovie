import { describe, expect, it } from 'vitest';
import { cooking, direction } from './page-transition';

describe('direction', () => {
  it('only covers the way between a collection and a recipe', () => {
    expect(direction('/', '/recipes/abc')).toBe('open');
    expect(direction('/favoriten', '/recipes/abc')).toBe('open');
    expect(direction('/recipes/abc', '/')).toBe('close');
    expect(direction('/', '/recipes/new')).toBeNull();
    expect(direction('/recipes/abc', '/recipes/abc/cook')).toBeNull();
  });
});

describe('cooking', () => {
  it('knows entering and leaving the cook view, also of a shared recipe', () => {
    expect(cooking('/recipes/abc', '/recipes/abc/cook')).toBe('start');
    expect(cooking('/s/xyz/cook', '/s/xyz')).toBe('stop');
    expect(cooking('/', '/recipes/abc')).toBeNull();
  });
});
