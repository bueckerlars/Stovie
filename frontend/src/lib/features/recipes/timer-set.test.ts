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

describe('TimerSet.progress', () => {
  it('follows the elapsed share, including added time and a restart', () => {
    const timers = new TimerSet();
    timers.start('Reis', 100);
    const [timer] = timers.timers;
    vi.advanceTimersByTime(50_000);
    expect(timers.progress(timer)).toBeCloseTo(0.5, 2);
    timers.adjust(timer.id, 100);
    expect(timers.progress(timer)).toBeCloseTo(0.25, 2);
    vi.advanceTimersByTime(151_000);
    expect(timers.progress(timer)).toBe(1);
    timers.adjust(timer.id, 60);
    expect(timers.progress(timer)).toBeCloseTo(0, 2);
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

describe('TimerSet alarm', () => {
  const run = () => {
    const vibrate = vi.fn();
    vi.stubGlobal('navigator', { vibrate });
    const timers = new TimerSet();
    timers.start('Ei', 1);
    vi.advanceTimersByTime(1_000);
    const rings = () => vibrate.mock.calls.filter(([p]) => p !== 0).length;
    return { timers, rings };
  };
  afterEach(() => vi.unstubAllGlobals());

  it('keeps ringing and gives up after 30 s, the popout stays', () => {
    const { timers, rings } = run();
    vi.advanceTimersByTime(60_000);
    expect(rings()).toBeGreaterThan(15);
    expect(rings()).toBeLessThanOrEqual(20);
    expect(timers.timers[0].alert).toBe(true);
    timers.stop();
  });

  it('stops at once when silenced', () => {
    const { timers, rings } = run();
    timers.silence();
    vi.advanceTimersByTime(10_000);
    expect(rings()).toBe(1);
    expect(timers.timers[0].alert).toBe(false);
    timers.stop();
  });
});
