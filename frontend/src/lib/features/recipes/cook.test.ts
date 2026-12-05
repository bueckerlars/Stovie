import { describe, expect, it } from 'vitest';
import { matchIngredients, stepParagraphs, stepUses } from './cook';

describe('stepParagraphs', () => {
  it('splits long steps at sentence ends, not at abbreviations', () => {
    const a = 'Das Mehl in eine große Schüssel sieben und in die Mitte eine Mulde drücken.';
    const b = 'Pizza bzw. Brötchen auf das heiße Blech setzen, z. B. mit einem Schieber.';
    expect(stepParagraphs(`${a} ${b}`)).toEqual([a, b]);
  });

  it('keeps short sentences together and respects line breaks', () => {
    expect(stepParagraphs('Rühren. Fertig.')).toEqual(['Rühren. Fertig.']);
    expect(stepParagraphs('Rühren.\n\nBacken.')).toEqual(['Rühren.', 'Backen.']);
  });
});

const plain = (...names: string[]) => names.map((name) => ({ name, group: null }));

describe('matchIngredients', () => {
  it('matches plurals and the short form of compounds', () => {
    const ingredients = plain('Mehl', 'Würfel Frischhefe', 'Zwiebel', 'Salz');
    const step = 'Mehl sieben, Hefe zerbröseln, Zwiebeln hacken.';
    expect(matchIngredients([step], ingredients)).toEqual([[true, true, true, false]]);
  });

  it('ignores measure words', () => {
    const step = 'Teig in Würfel schneiden';
    expect(matchIngredients([step], plain('Würfel Frischhefe'))).toEqual([[false]]);
  });

  it('tells the groups of a recipe apart', () => {
    const groups = {
      Vorteig: ['Mehl', 'Milch', 'Wasser', 'Zucker', 'frische Hefe'],
      Hauptteig: ['Mehl', 'Rapsöl', 'Eier', 'Salz'],
      'Oreo-Füllung': ['Oreo-Kekse', 'Butter'],
      Frosting: ['Frischkäse', 'Butter', 'Puderzucker', 'Vanillezucker']
    };
    const ingredients = Object.entries(groups).flatMap(([group, names]) =>
      names.map((name) => ({ name, group }))
    );
    const steps = [
      'Vorteig ansetzen: Milch und Wasser leicht erwärmen. Zucker und Hefe darin auflösen und mit dem Mehl für den Vorteig glatt verrühren.',
      'Hauptteig kneten: Das Mehl für den Hauptteig, Salz, Eier und Öl zum Vorteig geben und zu einem Hefeteig verkneten.',
      'Oreo-Füllung vorbereiten: Die Oreo-Kekse zerkleinern. Die Butter für die Füllung schmelzen. Zuerst die flüssige Butter auf den Teig streichen.',
      'Den Teig ausrollen und die Oreo-Masse darauf verteilen.',
      'Die Schnecken abgedeckt gehen lassen.',
      'Backen & Frosting: Frischkäse, weiche Butter, Puderzucker und Vanillezucker verrühren.',
      'Das Frosting auf die warmen Oreo-Schnecken streichen.'
    ];
    const got = matchIngredients(steps, ingredients, 'Oreo-Schnecken').map((used) =>
      ingredients.filter((_, i) => used[i]).map((i) => `${i.group}: ${i.name}`)
    );
    const of = (group: keyof typeof groups) => groups[group].map((n) => `${group}: ${n}`);
    expect(got).toEqual([
      of('Vorteig'),
      of('Hauptteig'),
      of('Oreo-Füllung'),
      [],
      [],
      of('Frosting'),
      []
    ]);
  });

  it('takes the next unused group when nothing else decides', () => {
    const ingredients = [
      { name: 'Mehl', group: 'A' },
      { name: 'Mehl', group: 'B' }
    ];
    expect(matchIngredients(['Mehl sieben.', 'Mehl zugeben.'], ingredients)).toEqual([
      [true, false],
      [false, true]
    ]);
  });
});

describe('stepUses', () => {
  it('lets a hand-picked selection override the text', () => {
    const ingredients = [
      { name: 'Mehl', group: 'A' },
      { name: 'Salz', group: null }
    ];
    const picked = [{ lines: [], groups: ['A'] }, null];
    expect(stepUses(['Salz', 'Salz'], ingredients, '', picked)).toEqual([
      [true, false],
      [false, true]
    ]);
  });
});
