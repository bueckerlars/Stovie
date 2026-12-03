import type { IngredientLine, ParsedIngredient, RecipeInput } from '$lib/api';
import { formatQuantity, parseQuantity } from '$lib/utils/quantity';

export type IngredientRow = {
  id: string;
  kind: 'ingredient';
  quantity: string;
  unit: string;
  name: string;
  note: string;
};
export type GroupRow = { id: string; kind: 'group'; title: string };
export type Row = IngredientRow | GroupRow;
export type ImageItem = { id: string; url: string };
/** `blob` is a picked image that is not uploaded yet; `id` is set once it is stored. */
export type StepImageDraft = { id?: string; url: string; blob?: Blob };
export type StepRow = { id: string; text: string; image?: StepImageDraft };

/** Everything the form edits, as plain strings (inputs) and rows (sortable lists). */
export type FormValues = {
  title: string;
  description: string;
  servings: string;
  prep: string;
  cook: string;
  /** A `group` row is a heading for the ingredient rows that follow it. */
  rows: Row[];
  steps: StepRow[];
  tags: string[];
  sourceUrl: string;
  sourceText: string;
  note: string;
};

let counter = 0;
export const newId = () => `row-${++counter}`;

export function emptyValues(): FormValues {
  return {
    title: '',
    description: '',
    servings: '',
    prep: '',
    cook: '',
    rows: [],
    steps: [{ id: newId(), text: '' }],
    tags: [],
    sourceUrl: '',
    sourceText: '',
    note: ''
  };
}

export const ingredientRow = (partial: Partial<IngredientRow> = {}): IngredientRow => ({
  id: newId(),
  kind: 'ingredient',
  quantity: '',
  unit: '',
  name: '',
  note: '',
  ...partial
});

export const groupRow = (title = ''): GroupRow => ({ id: newId(), kind: 'group', title });

type LineLike = Partial<Omit<IngredientLine, 'group'>> & { group?: string | null };

function toRow(line: LineLike): IngredientRow {
  return ingredientRow({
    quantity: formatQuantity(line.quantity ?? null, line.quantity_max),
    unit: line.unit ?? '',
    name: line.name || line.raw_text || '',
    note: line.note ?? ''
  });
}

/** Stored lines (each with a `group`) -> rows with a heading row wherever the group changes. */
export function rowsFromLines(lines: LineLike[]): Row[] {
  const rows: Row[] = [];
  let group: string | null = null;
  for (const line of lines) {
    const g = line.group ?? null;
    if (g !== group) {
      group = g;
      if (g) rows.push(groupRow(g));
    }
    rows.push(toRow(line));
  }
  return rows;
}

export function parsedToRows(items: ParsedIngredient[]): IngredientRow[] {
  return items.map(toRow);
}

const toNumber = (text: string): number | null => {
  const n = Number.parseInt(text, 10);
  return Number.isFinite(n) ? n : null;
};
const orNull = (text: string) => (text.trim() ? text.trim() : null);

/** Recipe (API detail or import draft) -> form values. */
export function valuesFromRecipe(
  r: Pick<
    RecipeInput,
    | 'title'
    | 'description'
    | 'servings'
    | 'prep_min'
    | 'cook_min'
    | 'ingredients'
    | 'steps'
    | 'tags'
    | 'source_url'
    | 'source_text'
    | 'note'
  > & { step_images?: ({ id: string; url: string } | string | null)[] }
): FormValues {
  return {
    title: r.title,
    description: r.description ?? '',
    servings: r.servings?.toString() ?? '',
    prep: r.prep_min?.toString() ?? '',
    cook: r.cook_min?.toString() ?? '',
    rows: rowsFromLines(r.ingredients),
    steps: r.steps.length
      ? r.steps.map((text, i) => {
          const image = r.step_images?.[i];
          return { id: newId(), text, ...(image && typeof image === 'object' ? { image } : {}) };
        })
      : emptyValues().steps,
    tags: [...r.tags],
    sourceUrl: r.source_url ?? '',
    sourceText: r.source_text ?? '',
    note: r.note ?? ''
  };
}

export function toIngredients(rows: Row[]): Partial<IngredientLine>[] {
  const out: Partial<IngredientLine>[] = [];
  let group: string | null = null;
  for (const row of rows) {
    if (row.kind === 'group') {
      group = orNull(row.title);
      continue;
    }
    if (!row.name.trim()) continue;
    const q = parseQuantity(row.quantity);
    const unit = orNull(row.unit);
    const note = orNull(row.note);
    const qtyText = row.quantity.trim();
    out.push({
      // Stored as given: the structured parts win, raw_text keeps what the person typed.
      raw_text:
        [qtyText, unit, row.name.trim()].filter(Boolean).join(' ') + (note ? `, ${note}` : ''),
      quantity: q?.quantity ?? null,
      quantity_max: q?.max ?? null,
      unit,
      name: row.name.trim(),
      note,
      group
    });
  }
  return out;
}

/** The steps that get saved, in saving order (empty ones are dropped). */
export const filledSteps = (steps: StepRow[]) => steps.filter((s) => s.text.trim());

export function toInput(v: FormValues): RecipeInput {
  return {
    title: v.title.trim(),
    description: orNull(v.description),
    servings: toNumber(v.servings),
    prep_min: toNumber(v.prep),
    cook_min: toNumber(v.cook),
    ingredients: toIngredients(v.rows),
    steps: filledSteps(v.steps).map((s) => s.text.trim()),
    tags: v.tags,
    source_url: orNull(v.sourceUrl),
    source_text: orNull(v.sourceText),
    note: orNull(v.note)
  };
}
