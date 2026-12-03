import { describe, expect, it } from 'vitest';
import { findTimeMentions, formatClock, splitStep } from './timers';

const seconds = (text: string) => findTimeMentions(text).map((m) => m.seconds);

describe('findTimeMentions', () => {
  it('parses minutes, hours and seconds in the usual German spellings', () => {
    expect(seconds('10 Minuten köcheln')).toEqual([600]);
    expect(seconds('1 Std. ruhen')).toEqual([3600]);
    expect(seconds('30 Min backen')).toEqual([1800]);
    expect(seconds('nach 45 Sek. wenden')).toEqual([45]);
    expect(seconds('2 Stunden gehen lassen')).toEqual([7200]);
    expect(seconds('1 Minute')).toEqual([60]);
  });

  it('takes the lower bound of a range', () => {
    expect(seconds('1–2 Stunden ziehen lassen')).toEqual([3600]);
    expect(seconds('5-10 Minuten')).toEqual([300]);
  });

  it('keeps the upper bound of a range', () => {
    expect(findTimeMentions('10 - 15 Minuten')[0].maxSeconds).toBe(900);
    expect(findTimeMentions('10 Minuten')[0].maxSeconds).toBeUndefined();
  });

  it('understands decimals and fractions', () => {
    expect(seconds('1,5 Stunden')).toEqual([5400]);
    expect(seconds('½ Stunde')).toEqual([1800]);
    expect(seconds('1 1/2 Std.')).toEqual([5400]);
  });

  it('merges hours followed by minutes', () => {
    const [m] = findTimeMentions('1 Std. 30 Min im Ofen');
    expect(m.seconds).toBe(5400);
    expect(m.text).toBe('1 Std. 30 Min');
  });

  it('finds several timers in one step', () => {
    expect(seconds('3 Minuten anbraten, dann 20 Minuten schmoren')).toEqual([180, 1200]);
  });

  it('ignores non-durations', () => {
    expect(seconds('200 °C vorheizen, 2 Zehen Knoblauch, Minze, 5 Esslöffel')).toEqual([]);
    expect(seconds('Zeit: 10 Minz')).toEqual([]);
  });
});

describe('splitStep', () => {
  it('keeps the text intact around the mention', () => {
    const parts = splitStep('Backen, 10 Minuten lang.');
    expect(parts.map((p) => p.text).join('')).toBe('Backen, 10 Minuten lang.');
    expect(parts.filter((p) => p.mention)).toHaveLength(1);
  });
});

describe('formatClock', () => {
  it('formats mm:ss and h:mm:ss', () => {
    expect(formatClock(65)).toBe('01:05');
    expect(formatClock(3725)).toBe('1:02:05');
    expect(formatClock(-3)).toBe('00:00');
  });
});
