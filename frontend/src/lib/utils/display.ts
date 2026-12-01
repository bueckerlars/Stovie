import { formatQuantity } from './quantity';

export type DisplayLine = {
  quantity: string;
  unit: string | null;
  name: string;
  note: string | null;
  group: string | null;
};

/** Lines as shown: the server scaled ones when `?servings=` was asked for, else the stored quantities. */
export function displayLines(recipe: {
  ingredients: {
    quantity: number | null;
    quantity_max: number | null;
    unit: string | null;
    name: string;
    note: string | null;
    group: string | null;
  }[];
  scaled_ingredients: (DisplayLine & { display?: string })[] | null;
}): DisplayLine[] {
  if (recipe.scaled_ingredients) return recipe.scaled_ingredients;
  return recipe.ingredients.map((i) => ({
    quantity: formatQuantity(i.quantity, i.quantity_max),
    unit: i.unit,
    name: i.name,
    note: i.note,
    group: i.group
  }));
}

export type LineGroup = { title: string | null; lines: DisplayLine[] };

export function groupLines(lines: DisplayLine[]): LineGroup[] {
  const groups: LineGroup[] = [];
  for (const line of lines) {
    const last = groups.at(-1);
    if (last && last.title === line.group) last.lines.push(line);
    else groups.push({ title: line.group, lines: [line] });
  }
  return groups;
}

export const totalMinutes = (r: { prep_min: number | null; cook_min: number | null }) =>
  (r.prep_min ?? 0) + (r.cook_min ?? 0);

export function formatMinutes(minutes: number): string {
  if (minutes < 60) return `${minutes} min`;
  const h = Math.floor(minutes / 60);
  const m = minutes % 60;
  return m ? `${h} Std. ${m} min` : `${h} Std.`;
}

/** One ingredient as plain text, e.g. "200 g Mehl, gesiebt". */
export const lineText = (l: DisplayLine) =>
  [l.quantity, l.unit, l.name].filter(Boolean).join(' ') + (l.note ? `, ${l.note}` : '');
