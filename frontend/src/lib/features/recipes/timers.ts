export type TimeMention = {
  /** Offsets of the matched text inside the step. */
  start: number;
  end: number;
  text: string;
  /** Duration to run; for a range ("1–2 Stunden") the lower bound. */
  seconds: number;
  /** Upper bound of a range. */
  maxSeconds?: number;
};

export type StartMention = (
  text: string,
  seconds: number,
  popup: HTMLElement | null,
  close: () => void
) => void;

const FRACTIONS: Record<string, number> = { '¼': 0.25, '½': 0.5, '¾': 0.75 };
const NUM = String.raw`(?:\d+(?:[.,]\d+)?(?:\s?[¼½¾]|\s\d/\d)?|[¼½¾]|\d+/\d+)`;
const UNIT = String.raw`(sekunden?|sek\.?|minuten?|min\.?|stunden?|std\.?|h)(?![\p{L}\d])`;
const PATTERN = new RegExp(
  String.raw`(?<![\p{L}\d.,/])(${NUM})(?:\s*[–-]\s*(${NUM}))?\s*${UNIT}`,
  'giu'
);

function toNumber(text: string): number {
  const t = text.trim().replace(',', '.');
  const mixed = t.match(/^(\d+)\s?(?:([¼½¾])|(\d)\/(\d))$/);
  if (mixed)
    return (
      Number(mixed[1]) + (mixed[2] ? FRACTIONS[mixed[2]] : Number(mixed[3]) / Number(mixed[4]))
    );
  if (FRACTIONS[t]) return FRACTIONS[t];
  const frac = t.match(/^(\d+)\/(\d+)$/);
  if (frac) return Number(frac[1]) / Number(frac[2]);
  return Number(t);
}

function perUnit(unit: string): number {
  const u = unit.toLowerCase();
  if (u.startsWith('s')) return u.startsWith('st') ? 3600 : 1;
  return u.startsWith('m') ? 60 : 3600;
}

/** Finds "10 Minuten", "1 Std.", "30 Min", "1–2 Stunden", "1 Std. 30 Min" in a step. */
export function findTimeMentions(step: string): TimeMention[] {
  const found: TimeMention[] = [];
  for (const m of step.matchAll(PATTERN)) {
    const seconds = Math.round(toNumber(m[1]) * perUnit(m[3]));
    if (!(seconds > 0)) continue;
    const mention: TimeMention = {
      start: m.index,
      end: m.index + m[0].length,
      text: m[0],
      seconds
    };
    const max = m[2] ? Math.round(toNumber(m[2]) * perUnit(m[3])) : 0;
    if (max > seconds) mention.maxSeconds = max;
    const prev = found.at(-1);
    // "1 Std. 30 Min": hours directly followed by minutes become one timer.
    if (
      prev &&
      prev.seconds % 3600 === 0 &&
      perUnit(m[3]) < 3600 &&
      /^\s*(?:und\s+)?$/i.test(step.slice(prev.end, mention.start))
    ) {
      found[found.length - 1] = {
        start: prev.start,
        end: mention.end,
        text: step.slice(prev.start, mention.end),
        seconds: prev.seconds + seconds,
        maxSeconds: mention.maxSeconds && prev.seconds + mention.maxSeconds
      };
    } else {
      found.push(mention);
    }
  }
  return found;
}

export type StepPart = { text: string; mention?: TimeMention };

/** Splits a step into plain and time mention parts, for highlighting. */
export function splitStep(step: string): StepPart[] {
  const parts: StepPart[] = [];
  let at = 0;
  for (const mention of findTimeMentions(step)) {
    if (mention.start > at) parts.push({ text: step.slice(at, mention.start) });
    parts.push({ text: mention.text, mention });
    at = mention.end;
  }
  if (at < step.length) parts.push({ text: step.slice(at) });
  return parts;
}

/** 65 -> "01:05", 3725 -> "1:02:05". */
export function formatClock(totalSeconds: number): string {
  const s = Math.max(0, Math.ceil(totalSeconds));
  const h = Math.floor(s / 3600);
  const mm = String(Math.floor((s % 3600) / 60)).padStart(2, '0');
  const ss = String(s % 60).padStart(2, '0');
  return h ? `${h}:${mm}:${ss}` : `${mm}:${ss}`;
}
