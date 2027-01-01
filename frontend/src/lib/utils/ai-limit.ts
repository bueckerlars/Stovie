/** "3 von 50", "3 · unbegrenzt" or "gesperrt". */
export function aiUsageLabel(used: number, limit: number | null): string {
  if (limit === 0) return 'gesperrt';
  return limit === null ? `${used} · unbegrenzt` : `${used} von ${limit}`;
}
