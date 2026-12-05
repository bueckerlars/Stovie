import { describe, expect, it } from 'vitest';
import { moveItem } from '$lib/utils/move';
import { formatQuantity, parseQuantity } from '$lib/utils/quantity';
import { displayLines, groupLines } from '$lib/utils/display';
import {
  groupRow,
  ingredientRow,
  rowsFromLines,
  toIngredients,
  valuesFromRecipe,
  toInput
} from './form-model';

describe('moveItem', () => {
  it('moves items and ignores out of range indexes', () => {
    expect(moveItem(['a', 'b', 'c'], 0, 2)).toEqual(['b', 'c', 'a']);
    expect(moveItem(['a', 'b', 'c'], 2, 1)).toEqual(['a', 'c', 'b']);
    expect(moveItem(['a', 'b'], 0, 5)).toEqual(['a', 'b']);
    expect(moveItem(['a', 'b'], -1, 0)).toEqual(['a', 'b']);
  });
});

describe('quantities', () => {
  it('formats and parses fractions, ranges and decimals', () => {
    expect(formatQuantity(1.5, null)).toBe('1½');
    expect(formatQuantity(0.25, null)).toBe('¼');
    expect(formatQuantity(1, 2)).toBe('1–2');
    expect(formatQuantity(0.37, null)).toBe('0,37');
    expect(formatQuantity(0.375, null)).toBe('⅜');
    expect(parseQuantity('⅜')).toEqual({ quantity: 0.375, max: null });
    expect(parseQuantity('1 1/2')).toEqual({ quantity: 1.5, max: null });
    expect(parseQuantity('1,5')).toEqual({ quantity: 1.5, max: null });
    expect(parseQuantity('½')).toEqual({ quantity: 0.5, max: null });
    expect(parseQuantity('1–2')).toEqual({ quantity: 1, max: 2 });
    expect(parseQuantity('eine Prise')).toBeNull();
    expect(parseQuantity('')).toBeNull();
  });
});

describe('ingredient rows and groups', () => {
  const lines = [
    { name: 'Mehl', quantity: 500, unit: 'g', note: null, group: 'Für den Teig' },
    { name: 'Eier', quantity: 2, unit: null, note: 'zimmerwarm', group: 'Für den Teig' },
    { name: 'Salz', quantity: null, unit: null, note: null, group: null }
  ];

  it('turns group changes into heading rows and back', () => {
    const rows = rowsFromLines(lines);
    expect(rows.map((r) => r.kind)).toEqual(['group', 'ingredient', 'ingredient', 'ingredient']);
    const back = toIngredients(rows);
    expect(back.map((l) => [l.name, l.group])).toEqual([
      ['Mehl', 'Für den Teig'],
      ['Eier', 'Für den Teig'],
      ['Salz', 'Für den Teig']
    ]);
  });

  it('reordering a heading row moves its group membership', () => {
    const rows = moveItem(rowsFromLines(lines), 0, 3);
    expect(toIngredients(rows).map((l) => l.group)).toEqual(
      [null, null, null, 'Für den Teig'].slice(0, 3)
    );
  });

  it('skips empty rows and sends structured parts', () => {
    const out = toIngredients([
      groupRow(''),
      ingredientRow({ quantity: '1½', unit: 'EL', name: 'Öl', note: 'kalt gepresst' }),
      ingredientRow({ name: '  ' })
    ]);
    expect(out).toHaveLength(1);
    expect(out[0]).toMatchObject({
      quantity: 1.5,
      unit: 'EL',
      name: 'Öl',
      note: 'kalt gepresst',
      group: null
    });
    expect(out[0].raw_text).toBe('1½ EL Öl, kalt gepresst');
  });

  it('round trips a recipe through the form', () => {
    const input = toInput(
      valuesFromRecipe({
        title: ' Kuchen ',
        description: null,
        servings: 4,
        prep_min: 10,
        cook_min: null,
        ingredients: lines,
        steps: ['Mischen', ''],
        tags: ['Backen'],
        source_url: null,
        source_text: 'Omas Buch',
        note: null
      })
    );
    expect(input).toMatchObject({
      title: 'Kuchen',
      servings: 4,
      prep_min: 10,
      cook_min: null,
      steps: ['Mischen'],
      source_text: 'Omas Buch'
    });
  });
});

describe('scaling display', () => {
  const base = {
    ingredients: [
      {
        raw_text: '',
        quantity: 2,
        quantity_max: null,
        unit: 'EL',
        name: 'Öl',
        note: null,
        group: null
      },
      {
        raw_text: '',
        quantity: 1,
        quantity_max: null,
        unit: null,
        name: 'Zwiebel',
        note: null,
        group: 'Soße'
      }
    ],
    scaled_ingredients: null
  };

  it('uses the stored quantities without ?servings', () => {
    expect(displayLines(base)[0]).toMatchObject({ quantity: '2', unit: 'EL', name: 'Öl' });
  });

  it('prefers the server scaled lines', () => {
    const scaled = [
      { display: '', quantity: '4', unit: 'EL', name: 'Öl', note: null, group: null }
    ];
    expect(displayLines({ ...base, scaled_ingredients: scaled })[0].quantity).toBe('4');
  });

  it('groups consecutive lines', () => {
    expect(groupLines(displayLines(base)).map((g) => g.title)).toEqual([null, 'Soße']);
  });
});

describe('step images', () => {
  it('stay with their step and are not sent as part of the recipe input', () => {
    const image = { id: 'img', url: '/api/v1/media/img' };
    const values = valuesFromRecipe({ ...stepImageRecipe, step_images: [null, image] });
    expect(values.steps.map((s) => s.image)).toEqual([undefined, image]);
    expect(toInput(values)).not.toHaveProperty('step_images');
  });
});

const stepImageRecipe = {
  title: 'x',
  description: null,
  servings: null,
  prep_min: null,
  cook_min: null,
  ingredients: [],
  steps: ['a', 'b'],
  tags: [],
  source_url: null,
  source_text: null,
  note: null
};

describe('step ingredients', () => {
  const line = (name: string, group: string) => ({ name, group, raw_text: name });
  const recipe = {
    title: 'T',
    description: null,
    servings: null,
    prep_min: null,
    cook_min: null,
    ingredients: [line('Mehl', 'Vorteig'), line('Mehl', 'Teig'), line('Salz', 'Teig')],
    steps: ['a', 'b'],
    step_ingredients: [{ lines: [2], groups: ['Vorteig'] }, null],
    tags: [],
    source_url: null,
    source_text: null,
    note: null
  };

  it('round-trips and follows a removed row', () => {
    const values = valuesFromRecipe(recipe);
    expect(toInput(values).step_ingredients).toEqual(recipe.step_ingredients);
    values.rows = values.rows.filter((r) => r.kind !== 'ingredient' || r.name !== 'Salz');
    expect(toInput(values).step_ingredients).toEqual([{ lines: [], groups: ['Vorteig'] }, null]);
  });
});
