import { ApiError, errorMessage } from '$lib/api';

/** Element id of the control that carries each problem; the ingredient quick-add stands for the whole list. */
export const FIELD_IDS: Record<string, string> = {
  title: 'recipe-title',
  description: 'recipe-description',
  servings: 'recipe-servings',
  prep_min: 'recipe-prep',
  cook_min: 'recipe-cook',
  source_url: 'recipe-source-url',
  source_text: 'recipe-source-text',
  note: 'recipe-note',
  ingredients: 'ingredient-quick'
};

const FIELD_NAMES: Record<string, string> = {
  title: 'Titel',
  description: 'Beschreibung',
  servings: 'Portionen',
  prep_min: 'Vorbereitung',
  cook_min: 'Kochen',
  source_url: 'Quelle (Link)',
  source_text: 'Quelle (Text)',
  note: 'Notiz',
  ingredients: 'Zutaten'
};

const CODE_FIELDS: Record<string, string> = {
  title_required: 'title',
  invalid_source_url: 'source_url',
  ingredient_empty: 'ingredients'
};

/** Problems the server tied to a field, as `{ elementId: German message }`. Empty for everything else. */
export function fieldProblems(error: unknown): Record<string, string> {
  if (!(error instanceof ApiError)) return {};
  const { code, errors } = error.problem;
  const out: Record<string, string> = {};
  const codeField = typeof code === 'string' ? CODE_FIELDS[code] : undefined;
  if (codeField) out[FIELD_IDS[codeField]] = errorMessage(error);
  if (code === 'validation_error' && Array.isArray(errors)) {
    for (const e of errors as { loc?: string[] }[]) {
      // loc is ['body', field, ...]
      const field = e.loc?.[1];
      if (field && FIELD_IDS[field]) {
        out[FIELD_IDS[field]] ??= `${FIELD_NAMES[field]}: Bitte prüfe diese Angabe.`;
      }
    }
  }
  return out;
}
