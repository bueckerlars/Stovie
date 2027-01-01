import { describe, expect, it } from 'vitest';
import { clampCrop } from './crop';

describe('clampCrop', () => {
  it('takes the shorter edge and cannot leave the picture', () => {
    expect(clampCrop(900, 500, 1, 450, 250)).toEqual({ side: 500, x: 450, y: 250 });
    expect(clampCrop(900, 500, 1, 0, 999)).toEqual({ side: 500, x: 250, y: 250 });
    expect(clampCrop(900, 500, 2, 9999, 0)).toEqual({ side: 250, x: 775, y: 125 });
  });

  it('never zooms out past the picture', () => {
    expect(clampCrop(400, 400, 0.2, 0, 0).side).toBe(400);
  });
});
