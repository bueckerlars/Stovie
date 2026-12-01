import { describe, expect, it } from 'vitest';
import { diffVersions, hasChanges } from './version-diff';

const base = {
  title: 'Gulasch',
  description: null,
  servings: 4,
  prep_min: 15,
  cook_min: null,
  tags: ['deftig'],
  source_url: null,
  source_text: null,
  ingredients: [
    {
      raw_text: '',
      quantity: 500,
      quantity_max: null,
      unit: 'g',
      name: 'Rindfleisch',
      note: null,
      group: null
    }
  ],
  steps: ['Anbraten', 'Schmoren']
};

describe('diffVersions', () => {
  it('is empty for equal content', () => {
    expect(hasChanges(diffVersions(base, base))).toBe(false);
  });

  it('reports changed scalars old to new and line changes', () => {
    const next = {
      ...base,
      title: 'Gulasch pur',
      servings: 6,
      tags: [],
      ingredients: [{ ...base.ingredients[0], quantity: 800 }],
      steps: ['Anbraten', 'Ablöschen', 'Schmoren']
    };
    const d = diffVersions(base, next);
    expect(d.fields).toEqual([
      { label: 'Titel', before: 'Gulasch', after: 'Gulasch pur' },
      { label: 'Portionen', before: '4', after: '6' },
      { label: 'Tags', before: 'deftig', after: '' }
    ]);
    expect(d.ingredients.map((l) => [l.kind, l.text])).toEqual([
      ['remove', '500 g Rindfleisch'],
      ['add', '800 g Rindfleisch']
    ]);
    expect(d.steps.map((l) => l.kind)).toEqual(['same', 'add', 'same']);
    expect(hasChanges(d)).toBe(true);
  });
});
