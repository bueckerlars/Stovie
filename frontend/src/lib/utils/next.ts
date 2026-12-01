/** `?next=` target after login: only same-origin relative paths ("/x"), never "//host", "/\host" or schemes. */
export function safeNext(value: string | null | undefined): string | null {
  if (!value || !value.startsWith('/') || value.startsWith('//') || value.startsWith('/\\')) {
    return null;
  }
  // Control characters (tab, newline) are stripped by browsers and could turn "/\t/host" into "//host".
  // eslint-disable-next-line no-control-regex
  return /[\u0000-\u001f\\]/.test(value) ? null : value;
}
