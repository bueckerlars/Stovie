import { describe, expect, it } from 'vitest';
import { ApiError } from '$lib/api';
import { defaultValues, serverProblems, toInput, validate } from './share-model';

const custom = (slug: string) => ({ ...defaultValues(), linkMode: 'custom' as const, slug });

describe('validate', () => {
  it('needs nothing for a random link', () => {
    expect(validate(defaultValues())).toEqual({});
  });
  it.each(['abc', 'omas-apfelkuchen', 'a1-b2', 'a'.repeat(64)])('accepts %s', (slug) => {
    expect(validate(custom(slug))).toEqual({});
  });
  it.each(['', 'ab', 'Abc', '-abc', 'abc-', 'ab c', 'äpfel', 'a'.repeat(65)])(
    'rejects "%s"',
    (slug) => {
      expect(Object.keys(validate(custom(slug)))).toEqual(['share-slug']);
    }
  );
});

describe('toInput', () => {
  it('sends a random link without slug and without expiry by default', () => {
    expect(toInput(defaultValues())).toEqual({
      kind: 'internal',
      slug: null,
      label: null,
      expires_at: null
    });
  });
  it('trims, and turns the expiry choice into a timestamp', () => {
    const now = new Date('2026-01-01T00:00:00Z');
    const input = toInput(
      { ...custom(' mein-link '), kind: 'public', label: ' Oma ', expiry: '7' },
      now
    );
    expect(input).toMatchObject({ slug: 'mein-link', label: 'Oma', kind: 'public' });
    expect(input.expires_at).toBe('2026-01-08T00:00:00.000Z');
  });
});

describe('serverProblems', () => {
  const problems = (code: string) => serverProblems(new ApiError(409, { code, status: 409 }));
  it('maps slug codes to the name field', () => {
    expect(problems('slug_taken')).toEqual({
      'share-slug': expect.stringContaining('gibt es schon')
    });
    expect(Object.keys(problems('slug_reserved'))).toEqual(['share-slug']);
    expect(Object.keys(problems('slug_invalid'))).toEqual(['share-slug']);
  });
  it('maps a past expiry to the expiry field and ignores everything else', () => {
    expect(Object.keys(problems('expires_in_past'))).toEqual(['share-expiry']);
    expect(problems('rate_limited')).toEqual({});
    expect(serverProblems(new Error('x'))).toEqual({});
  });
});
