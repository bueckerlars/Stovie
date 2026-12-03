import { describe, expect, it } from 'vitest';
import { matchIngredients, stepParagraphs } from './cook';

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

describe('matchIngredients', () => {
  it('matches plurals and the short form of compounds', () => {
    const names = ['Mehl', 'Würfel Frischhefe', 'Zwiebel', 'Salz'];
    const step = 'Mehl sieben, Hefe zerbröseln, Zwiebeln hacken.';
    expect(matchIngredients(step, names)).toEqual([true, true, true, false]);
  });

  it('ignores measure words', () => {
    expect(matchIngredients('Teig in Würfel schneiden', ['Würfel Frischhefe'])).toEqual([false]);
  });
});
