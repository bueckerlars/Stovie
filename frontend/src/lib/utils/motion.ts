/** Duration for a Svelte transition: none with reduced motion. */
export const motion = (ms: number) =>
  window.matchMedia?.('(prefers-reduced-motion: reduce)').matches ? 0 : ms;
