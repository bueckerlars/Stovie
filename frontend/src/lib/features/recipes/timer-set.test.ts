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

describe('TimerSet.adjust', () => {
  it('shifts a running timer and restarts a finished one', () => {
    const timers = new TimerSet();
    timers.start('Teig', 120);
    const [timer] = timers.timers;
    timers.adjust(timer.id, 60);
    expect(Math.round(timers.remaining(timer))).toBe(180);

    vi.advanceTimersByTime(181_000);
    expect(timer.done).toBe(true);
    timers.adjust(timer.id, 60);
    expect(timer.done).toBe(false);
    expect(Math.round(timers.remaining(timer))).toBe(60);
    vi.advanceTimersByTime(61_000);
    expect(timer.done).toBe(true);
    timers.stop();
  });
});

describe('TimerSet stopwatch', () => {
  it('counts up, keeps its time while paused and never rings', () => {
    const timers = new TimerSet();
    timers.startStopwatch();
    const [watch] = timers.timers;
    vi.advanceTimersByTime(5_000);
    expect(timers.elapsed(watch)).toBe(5);
    timers.toggle(watch.id);
    vi.advanceTimersByTime(10_000);
    expect(timers.elapsed(watch)).toBe(5);
    timers.toggle(watch.id);
    vi.advanceTimersByTime(2_000);
    expect(timers.elapsed(watch)).toBe(7);
    expect(watch.done).toBe(false);
    timers.stop();
  });
});
