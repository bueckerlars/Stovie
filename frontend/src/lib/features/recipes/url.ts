/** http(s) only: anything else (javascript:, data:) is shown as text, never linked. */
export function safeHref(value: string | null | undefined): string | null {
  if (!value) return null;
  try {
    const url = new URL(value);
    return url.protocol === 'http:' || url.protocol === 'https:' ? url.href : null;
  } catch {
    return null;
  }
}

export const hostOf = (href: string) => new URL(href).hostname.replace(/^www\./, '');
