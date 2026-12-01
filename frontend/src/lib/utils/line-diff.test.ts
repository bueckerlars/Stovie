import { describe, expect, it } from 'vitest';
import { lineDiff } from './line-diff';

const show = (a: string[], b: string[]) =>
  lineDiff(a, b).map((l) => `${{ same: ' ', add: '+', remove: '-' }[l.kind]}${l.text}`);

describe('lineDiff', () => {
  it('marks identical lists as unchanged', () => {
    expect(show(['a', 'b'], ['a', 'b'])).toEqual([' a', ' b']);
  });
  it('handles empty sides', () => {
    expect(show([], ['a'])).toEqual(['+a']);
    expect(show(['a'], [])).toEqual(['-a']);
    expect(show([], [])).toEqual([]);
  });
  it('finds insertions, deletions and replacements in order', () => {
    expect(show(['a', 'b', 'c'], ['a', 'x', 'c', 'd'])).toEqual([' a', '-b', '+x', ' c', '+d']);
  });
  it('keeps the common subsequence when lines move', () => {
    expect(show(['a', 'b', 'c'], ['b', 'c', 'a'])).toEqual(['-a', ' b', ' c', '+a']);
  });
  it('treats duplicates positionally', () => {
    expect(show(['a', 'a'], ['a'])).toEqual([' a', '-a']);
  });
});
