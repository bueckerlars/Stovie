/**
 * One per group of choices: returns an action for the selection marker, which then slides over
 * from where the marker was before.
 */
export function createGlide() {
  let last: { left: number; top: number } | undefined;

  return (node: HTMLElement) => {
    const { left, top, height } = node.getBoundingClientRect();
    if (!height) return; // Hidden group.
    const from = last;
    last = { left, top };
    if (!from || (from.left === left && from.top === top)) return;
    if (window.matchMedia?.('(prefers-reduced-motion: reduce)').matches) return;
    node.animate?.(
      [
        { transform: `translate(${from.left - left}px, ${from.top - top}px)` },
        { transform: 'none' }
      ],
      { duration: 240, easing: 'cubic-bezier(0.2, 0, 0, 1)' }
    );
  };
}
