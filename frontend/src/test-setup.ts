import '@testing-library/jest-dom/vitest';

// jsdom has no ResizeObserver; Bits UI sliders and popovers need one.
globalThis.ResizeObserver ??= class {
  observe() {}
  unobserve() {}
  disconnect() {}
};

// jsdom has no Web Animations API, which Svelte transitions use: finish at once.
Element.prototype.animate ??= () => {
  const animation = { cancel() {}, currentTime: 0, startTime: 0 } as unknown as Animation;
  queueMicrotask(() => animation.onfinish?.(null as never));
  return animation;
};
