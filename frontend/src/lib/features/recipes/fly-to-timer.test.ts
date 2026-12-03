import { describe, expect, it } from 'vitest';
import { flight } from './fly-to-timer';

describe('flight', () => {
  it('starts on the popup and lands exactly on the timer box', () => {
    const frames = flight(
      { left: 200, top: 100, width: 240, height: 150 },
      { left: 10, top: 500, width: 192, height: 56 }
    );
    expect(frames[0]).toEqual({
      transform: 'translate(200px, 100px)',
      width: '240px',
      height: '150px'
    });
    expect(frames.at(-1)).toEqual({
      transform: 'translate(10px, 500px)',
      width: '192px',
      height: '56px'
    });
  });

  it('never passes the target', () => {
    const frames = flight(
      { left: 200, top: 100, width: 240, height: 150 },
      { left: 10, top: 500, width: 192, height: 56 }
    );
    for (const frame of frames) {
      const [x, y] = String(frame.transform)
        .match(/-?[\d.]+/g)!
        .map(Number);
      expect(x).toBeGreaterThanOrEqual(10 - 0.001);
      expect(y + parseFloat(String(frame.height))).toBeLessThanOrEqual(556 + 0.001);
    }
  });
});
