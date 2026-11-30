import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { TimerSet } from './timer-set.svelte';

beforeEach(() => vi.useFakeTimers());
afterEach(() => vi.useRealTimers());

describe('TimerSet', () => {
  it('runs several timers, counts down and marks finished ones', () => {
    const timers = new TimerSet();
    timers.start('Nudeln', 60);
    timers.start('Soße', 120);
    vi.advanceTimersByTime(61_000);
    const [a, b] = timers.timers;
    expect(a.done).toBe(true);
    expect(b.done).toBe(false);
    expect(Math.round(timers.remaining(b))).toBe(59);
    timers.remove(a.id);
    expect(timers.timers).toHaveLength(1);
    timers.stop();
  });
});
