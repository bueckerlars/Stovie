/** Pure helpers of the cook view: readable paragraphs and the ingredients a step talks about. */

const SENTENCE_END = /(?<=[\p{L}\d°)"“]{3}[.!?])(?<!(?:bzw|evtl|inkl|ggf)\.)\s+(?=[\p{Lu}„"])/u;
const SHORT = 60;

/** One paragraph per sentence; short sentences stick to the one before. */
export function stepParagraphs(step: string): string[] {
  const out: string[] = [];
  for (const block of step.split(/\n+/)) {
    let current = '';
    for (const sentence of block.split(SENTENCE_END)) {
      if (!sentence.trim()) continue;
      if (current && current.length >= SHORT && sentence.length >= SHORT / 2) {
        out.push(current);
        current = '';
      }
      current = current ? `${current} ${sentence}` : sentence;
    }
    if (current) out.push(current);
  }
  return out;
}

const words = (text: string) => text.toLowerCase().match(/\p{L}{3,}/gu) ?? [];
/** "Würfel", "Prise": part of the amount, not the ingredient. */
const MEASURES = new Set(['würfel', 'prise', 'bund', 'dose', 'päckchen', 'zehe', 'zehen', 'stück']);

/**
 * Which ingredients a step names, by word: "Zwiebel" matches "Zwiebeln", "Hefe" matches "Frischhefe".
 * shortcut: no catalogue, so "die restlichen Zutaten" or "den Teig" match nothing; revisit with the
 * ingredient catalogue (0.2.0).
 */
export function matchIngredients(step: string, names: string[]): boolean[] {
  const said = words(step);
  return names.map((name) =>
    words(name)
      .filter((w) => !MEASURES.has(w))
      .some((word) => said.some((s) => s.startsWith(word) || (s.length >= 4 && word.endsWith(s))))
  );
}
