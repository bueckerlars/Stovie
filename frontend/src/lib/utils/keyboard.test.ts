import { afterEach, describe, expect, it, vi } from 'vitest';
import { trackKeyboard } from './keyboard';

describe('trackKeyboard', () => {
  afterEach(() => vi.unstubAllGlobals());

  it('reports the covered height, but not while zoomed', () => {
    const view = Object.assign(new EventTarget(), { height: 500, offsetTop: 0, scale: 1 });
    vi.stubGlobal('visualViewport', view);
    vi.stubGlobal('innerHeight', 800);
    const covered = () => document.documentElement.style.getPropertyValue('--keyboard');
    const stop = trackKeyboard();
    view.dispatchEvent(new Event('resize'));
    expect(covered()).toBe('300px');
    view.scale = 2;
    view.dispatchEvent(new Event('resize'));
    expect(covered()).toBe('0px');
    stop?.();
  });
});
