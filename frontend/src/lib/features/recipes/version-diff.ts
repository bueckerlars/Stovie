import type { RecipeVersionContent } from '$lib/api';
import { displayLines, formatMinutes, lineText } from '$lib/utils/display';
import { lineDiff, type DiffLine } from '$lib/utils/line-diff';

export type FieldChange = { label: string; before: string; after: string };
export type VersionDiff = { fields: FieldChange[]; ingredients: DiffLine[]; steps: DiffLine[] };

type Content = Pick<
  RecipeVersionContent,
  | 'title'
  | 'description'
  | 'servings'
  | 'prep_min'
  | 'cook_min'
  | 'tags'
  | 'source_url'
  | 'source_text'
  | 'ingredients'
  | 'steps'
> & {
  step_image_ids?: (string | null)[];
  step_ingredients?: RecipeVersionContent['step_ingredients'];
  step_images?: ({ id: string } | null)[];
};

const minutes = (m: number | null) => (m ? formatMinutes(m) : '');

const scalars = (c: Content): [string, string][] => [
  ['Titel', c.title],
  ['Beschreibung', c.description ?? ''],
  ['Portionen', c.servings ? String(c.servings) : ''],
  ['Vorbereitung', minutes(c.prep_min)],
  ['Kochzeit', minutes(c.cook_min)],
  ['Tags', c.tags.join(', ')],
  ['Quelle', [c.source_url, c.source_text].filter(Boolean).join(' · ')]
];

const ingredientTexts = (c: Content) =>
  displayLines({ ingredients: c.ingredients, scaled_ingredients: null }).map(lineText);

/** Old version against the current one. Scalars only appear when they differ. */
export function diffVersions(before: Content, after: Content): VersionDiff {
  const old = scalars(before);
  const fields = scalars(after).flatMap(([label, value], i) =>
    old[i][1] === value ? [] : [{ label, before: old[i][1], after: value }]
  );
  // Versions carry ids, the current recipe carries image objects.
  const imageIds = (c: Content) =>
    c.steps.map((_, i) => c.step_image_ids?.[i] ?? c.step_images?.[i]?.id ?? null);
  const count = (ids: (string | null)[]) => String(ids.filter(Boolean).length);
  const [a, b] = [imageIds(before), imageIds(after)];
  if (a.filter(Boolean).join() !== b.filter(Boolean).join())
    fields.push({ label: 'Schrittbilder', before: count(a), after: count(b) });
  const picks = (c: Content) =>
    c.steps.flatMap((_, i) => {
      const pick = c.step_ingredients?.[i];
      if (!pick) return [];
      const names = [...pick.groups, ...pick.lines.map((n) => c.ingredients[n]?.name)];
      return [`Schritt ${i + 1}: ${names.join(', ')}`];
    });
  const [was, now] = [picks(before).join(' · '), picks(after).join(' · ')];
  if (was !== now) fields.push({ label: 'Zutaten je Schritt', before: was, after: now });
  return {
    fields,
    ingredients: lineDiff(ingredientTexts(before), ingredientTexts(after)),
    steps: lineDiff(before.steps, after.steps)
  };
}

export const hasChanges = (d: VersionDiff) =>
  d.fields.length > 0 || [...d.ingredients, ...d.steps].some((l) => l.kind !== 'same');
