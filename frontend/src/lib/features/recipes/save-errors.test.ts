import { describe, expect, it } from 'vitest';
import { ApiError } from '$lib/api';
import { fieldProblems } from './save-errors';

const problem = (extra: Record<string, unknown>) => new ApiError(422, { status: 422, ...extra });

describe('fieldProblems', () => {
  it('maps domain codes to the field and a German message', () => {
    expect(fieldProblems(problem({ code: 'title_required' }))).toEqual({
      'recipe-title': 'Gib dem Rezept einen Titel.'
    });
    expect(Object.keys(fieldProblems(problem({ code: 'invalid_source_url' })))).toEqual([
      'recipe-source-url'
    ]);
    expect(Object.keys(fieldProblems(problem({ code: 'ingredient_empty' })))).toEqual([
      'ingredient-quick'
    ]);
  });

  it('maps validation_error locations and ignores non-field problems', () => {
    const errors = [{ loc: ['body', 'servings'], code: 'greater_than' }];
    expect(Object.keys(fieldProblems(problem({ code: 'validation_error', errors })))).toEqual([
      'recipe-servings'
    ]);
    expect(fieldProblems(new ApiError(500, { code: 'internal_error' }))).toEqual({});
    expect(fieldProblems(new Error('offline'))).toEqual({});
  });
});
