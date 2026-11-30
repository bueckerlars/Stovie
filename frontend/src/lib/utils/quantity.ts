const FRACTIONS: [number, string][] = [
  [0.25, '¼'],
  [1 / 3, '⅓'],
  [0.5, '½'],
  [2 / 3, '⅔'],
  [0.75, '¾']
];

/** 1.5 -> "1½", 0.25 -> "¼", 2 -> "2", 0.37 -> "0,37" (German decimal comma). */
export function formatNumber(value: number): string {
  const whole = Math.floor(value + 1e-9);
  const rest = value - whole;
  if (rest < 0.01) return String(whole);
  const fraction = FRACTIONS.find(([f]) => Math.abs(rest - f) < 0.02);
  if (fraction) return `${whole || ''}${fraction[1]}`;
  return String(Math.round(value * 100) / 100).replace('.', ',');
}

export function formatQuantity(quantity: number | null, max?: number | null): string {
  if (quantity === null) return '';
  return max !== null && max !== undefined && max > quantity
    ? `${formatNumber(quantity)}–${formatNumber(max)}`
    : formatNumber(quantity);
}

const UNICODE: Record<string, number> = { '¼': 0.25, '⅓': 1 / 3, '½': 0.5, '⅔': 2 / 3, '¾': 0.75 };

function parseOne(text: string): number | null {
  const t = text.trim().replace(',', '.');
  if (!t) return null;
  const match = t.match(/^(\d+(?:\.\d+)?)?\s*([¼⅓½⅔¾]|\d+\/\d+)?$/);
  if (!match || (!match[1] && !match[2])) return null;
  const frac = match[2]
    ? (UNICODE[match[2]] ?? Number(match[2].split('/')[0]) / Number(match[2].split('/')[1]))
    : 0;
  const value = Number(match[1] ?? 0) + frac;
  return Number.isFinite(value) ? value : null;
}

/** "1,5", "1 1/2", "1½", "½", "1-2" -> {quantity, max}. Unparseable text -> null. */
export function parseQuantity(text: string): { quantity: number; max: number | null } | null {
  const parts = text.split(/\s*[–-]\s*/);
  if (parts.length > 2) return null;
  const quantity = parseOne(parts[0]);
  if (quantity === null) return null;
  if (parts.length === 1) return { quantity, max: null };
  const max = parseOne(parts[1]);
  return max === null ? null : { quantity, max: max > quantity ? max : null };
}
