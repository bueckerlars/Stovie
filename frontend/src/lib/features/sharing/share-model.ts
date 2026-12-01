import { ApiError, errorMessage, type Share, type ShareInput, type ShareKind } from '$lib/api';

export type LinkMode = 'random' | 'custom';
export type Expiry = 'never' | '1' | '7' | '30';

export type ShareValues = {
  kind: ShareKind;
  linkMode: LinkMode;
  slug: string;
  label: string;
  expiry: Expiry;
};

export const defaultValues = (): ShareValues => ({
  kind: 'internal',
  linkMode: 'random',
  slug: '',
  label: '',
  expiry: 'never'
});

export const EXPIRY_OPTIONS: { value: Expiry; label: string }[] = [
  { value: 'never', label: 'Nie' },
  { value: '1', label: '1 Tag' },
  { value: '7', label: '7 Tage' },
  { value: '30', label: '30 Tage' }
];

/** Element ids of the controls that carry a problem (focus + aria-invalid target). */
export const FIELD_IDS = { slug: 'share-slug', expiry: 'share-expiry' } as const;

// 3 to 64 characters, a-z 0-9 and hyphen, no hyphen at either end (same rule as the backend).
const SLUG_RULE = /^[a-z0-9][a-z0-9-]{1,62}[a-z0-9]$/;

const problem = (code: string) => errorMessage(new ApiError(422, { code }));

/** Client side checks before sending; the server stays the authority (taken/reserved). */
export function validate(values: ShareValues): Record<string, string> {
  if (values.linkMode === 'custom' && !SLUG_RULE.test(values.slug.trim())) {
    return { [FIELD_IDS.slug]: problem('slug_invalid') };
  }
  return {};
}

export function toInput(values: ShareValues, now = new Date()): ShareInput {
  const days = values.expiry === 'never' ? null : Number(values.expiry);
  return {
    kind: values.kind,
    slug: values.linkMode === 'custom' ? values.slug.trim() : null,
    label: values.label.trim() || null,
    expires_at: days ? new Date(now.getTime() + days * 86_400_000).toISOString() : null
  };
}

/** Server problems tied to a field, as `{ elementId: German message }`. */
export function serverProblems(error: unknown): Record<string, string> {
  const code = error instanceof ApiError ? error.problem.code : undefined;
  if (code === 'slug_taken' || code === 'slug_invalid' || code === 'slug_reserved') {
    return { [FIELD_IDS.slug]: errorMessage(error) };
  }
  if (code === 'expires_in_past') return { [FIELD_IDS.expiry]: errorMessage(error) };
  return {};
}

export const isActive = (share: Share, now = Date.now()) =>
  !share.revoked_at && (!share.expires_at || new Date(share.expires_at).getTime() > now);

/** Stored urls may be relative; always show and copy the full address. */
export const absoluteUrl = (url: string) =>
  typeof location === 'undefined' ? url : new URL(url, location.origin).href;
