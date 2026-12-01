import '@testing-library/jest-dom/vitest';

// jsdom has no ResizeObserver; Bits UI sliders and popovers need one.
globalThis.ResizeObserver ??= class {
  observe() {}
  unobserve() {}
  disconnect() {}
};
