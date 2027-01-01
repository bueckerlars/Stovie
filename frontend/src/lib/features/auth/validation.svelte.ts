import { tick } from 'svelte';
import * as v from 'valibot';

// The server checks all of this again (identity/domain/model.py).
const emailMessage = 'Bitte gib eine gültige E-Mail-Adresse an.';
const email = v.pipe(v.string(), v.trim(), v.email(emailMessage), v.maxLength(254, emailMessage));
// Characters are counted as the server does: an emoji is one, not two.
const newPassword = v.pipe(
  v.string(),
  v.check((value) => [...value].length >= 12, 'Mindestens 12 Zeichen.'),
  v.maxBytes(72, 'Höchstens 72 Byte (Umlaute und Emojis zählen mehrfach).')
);
const displayName = v.pipe(
  v.string(),
  v.trim(),
  v.nonEmpty('Bitte gib deinen Namen an.'),
  v.check((value) => [...value].length <= 80, 'Höchstens 80 Zeichen.')
);

export const loginSchema = v.object({
  email,
  password: v.pipe(v.string(), v.nonEmpty('Bitte gib dein Passwort ein.'))
});
export const accountSchema = v.object({ displayName, email, password: newPassword });
export const resetSchema = v.object({ password: newPassword });

export type FieldErrors<T> = Partial<Record<keyof T, string>>;

/** Errors appear with the first submit and then follow the input. */
export function validation<T extends v.ObjectEntries>(
  schema: v.ObjectSchema<T, undefined>,
  values: () => Record<keyof T, string>
) {
  let submitted = $state(false);
  const errors = $derived.by(() => {
    const found: FieldErrors<T> = {};
    if (!submitted) return found;
    for (const issue of v.safeParse(schema, values()).issues ?? []) {
      found[issue.path?.[0].key as keyof T] ??= issue.message;
    }
    return found;
  });

  return {
    get errors() {
      return errors;
    },
    /** Call on submit. If something is wrong, moves to the first such field. */
    check(form: ParentNode = document) {
      submitted = true;
      const valid = v.is(schema, values());
      if (!valid) {
        void tick().then(() => form.querySelector<HTMLElement>('[aria-invalid="true"]')?.focus());
      }
      return valid;
    }
  };
}
