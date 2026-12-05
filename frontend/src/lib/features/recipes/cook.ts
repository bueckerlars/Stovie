/** Pure helpers of the cook view: readable paragraphs and the ingredients a step talks about. */

import type { StepIngredients } from '$lib/api';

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

type Ingredient = { name: string; group: string | null };

/** "Würfel", "Prise": part of the amount, not the ingredient. */
const MEASURES = new Set(['würfel', 'prise', 'bund', 'dose', 'päckchen', 'zehe', 'zehen', 'stück']);
const FILLER = new Set(['und', 'oder', 'zum', 'zur', 'mit', 'für', 'in', 'an']);
/** "Hefeteig", "Oreo-Masse": something made earlier, not an ingredient. */
const PRODUCT = /(teig|masse|füllung)(e?s|n)?$/;
const INFLECTION = /^(n|en|e|s|er)?$/;
const TOKEN = /\p{L}+(?:-\p{L}+)*/gu;
const TARGET = /^\s+für\s+(?:den|die|das)\s+(\p{L}+(?:-\p{L}+)*)/u;

const nameWords = (name: string) =>
  (name.toLowerCase().match(/\p{L}{2,}/gu) ?? []).filter((w) => !MEASURES.has(w) && !FILLER.has(w));

/** 2: the same word or its plural, 1: part of a compound, 0: unrelated. */
function quality(said: string, word: string): number {
  const [short, long] = said.length < word.length ? [said, word] : [word, said];
  if (long.startsWith(short) && INFLECTION.test(long.slice(short.length))) return 2;
  if (word.length >= 3 && said.startsWith(word)) return 1;
  return (said.length >= 4 || said === 'öl') && word.endsWith(said) ? 1 : 0;
}

/** One entry per mention: the ingredients it could mean and the group named right after it. */
function mentions(step: string, ingredients: Ingredient[]) {
  const names = ingredients.map((i) => nameWords(i.name));
  return [...step.matchAll(TOKEN)].flatMap((token) => {
    const whole = token[0].toLowerCase();
    if (PRODUCT.test(whole)) return [];
    const target = TARGET.exec(step.slice(token.index + whole.length))?.[1].toLowerCase();
    return whole.split('-').flatMap((said) => {
      const scores = names.map((words) => Math.max(0, ...words.map((w) => quality(said, w))));
      const best = Math.max(0, ...scores);
      if (!best) return [];
      const found = scores.flatMap((score, i) => (score === best ? [i] : []));
      const named = target
        ? found.filter((i) => {
            const group = ingredients[i].group?.toLowerCase();
            return group && (group.endsWith(target) || target.endsWith(group));
          })
        : [];
      return [{ found, named }];
    });
  });
}

/**
 * Per step, which ingredients it uses. "Zwiebel" matches "Zwiebeln", "Hefe" matches "Frischhefe".
 * An ingredient listed in several groups is decided by: the group named in the text, then the group of
 * the step's other ingredients, then the first one no earlier step has used.
 * shortcut: word rules only, "die restlichen Zutaten" matches nothing; store the links per step if
 * that is not enough.
 */
export function matchIngredients(
  steps: string[],
  ingredients: Ingredient[],
  title = ''
): boolean[][] {
  const used = new Set<number>();
  const groupOf = (i: number) => ingredients[i].group;
  const oneGroup = (list: number[]) => new Set(list.map(groupOf)).size === 1;

  return steps.map((step) => {
    // The dish's own name ("Oreo-Schnecken") is not an ingredient.
    const all = mentions(title ? step.split(title).join(' ') : step, ingredients);
    const clear = all.flatMap((m) => (m.named.length ? m.named : oneGroup(m.found) ? m.found : []));
    const hit = new Set(clear);

    for (const { found, named } of all) {
      // Already decided by an unambiguous or explicit mention of the same thing.
      if (
        named.length ||
        oneGroup(found) ||
        all.some((m) => m.named.some((i) => found.includes(i)))
      )
        continue;
      const votes = found.map(
        (i) => new Set(clear.filter((c) => !found.includes(c) && groupOf(c) === groupOf(i))).size
      );
      const top = Math.max(...votes);
      let pick = top ? found.filter((_, k) => votes[k] === top) : found;
      if (!oneGroup(pick)) {
        const fresh = pick.find((i) => !used.has(i));
        if (fresh !== undefined) pick = pick.filter((i) => groupOf(i) === groupOf(fresh));
      }
      pick.forEach((i) => hit.add(i));
    }

    hit.forEach((i) => used.add(i));
    return ingredients.map((_, i) => hit.has(i));
  });
}

/** Per step: what was picked by hand, else what the text says. */
export function stepUses(
  steps: string[],
  ingredients: Ingredient[],
  title: string,
  picked: (StepIngredients | null)[] = []
): boolean[][] {
  return matchIngredients(steps, ingredients, title).map((auto, i) => {
    const pick = picked[i];
    if (!pick) return auto;
    return ingredients.map(
      ({ group }, n) => pick.lines.includes(n) || (group !== null && pick.groups.includes(group))
    );
  });
}
