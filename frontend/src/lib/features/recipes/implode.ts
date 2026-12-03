const IMPLODE = 150;
const BURST = 280;

/** A throwaway element above the cook view, gone when its animation ends. */
function fleeting(
  node: HTMLElement,
  style: Partial<CSSStyleDeclaration>,
  frames: Keyframe[],
  options: KeyframeAnimationOptions
) {
  Object.assign(node.style, {
    position: 'fixed',
    margin: '0',
    pointerEvents: 'none',
    zIndex: '60',
    ...style
  });
  node.setAttribute('aria-hidden', 'true');
  document.body.append(node);
  void node.animate(frames, { fill: 'both', ...options }).finished.finally(() => node.remove());
}

/** Sparks and a ring where the box collapsed. */
function burst(x: number, y: number, delay: number) {
  const timing = { delay, duration: BURST, easing: 'cubic-bezier(0.1, 0.8, 0.3, 1)' };
  const dot = (size: number): Partial<CSSStyleDeclaration> => ({
    left: `${x - size / 2}px`,
    top: `${y - size / 2}px`,
    width: `${size}px`,
    height: `${size}px`,
    borderRadius: '50%'
  });
  fleeting(
    document.createElement('div'),
    { ...dot(24), border: '2px solid var(--primary)' },
    [
      { opacity: 0, transform: 'scale(0.2)' },
      { opacity: 0.9, offset: 0.05 },
      { opacity: 0, transform: 'scale(4)' }
    ],
    timing
  );
  const count = 16;
  for (let i = 0; i < count; i++) {
    const angle = (i / count) * Math.PI * 2 + (Math.random() - 0.5) * 0.4;
    const reach = 28 + Math.random() * 36;
    const dx = Math.cos(angle) * reach;
    const dy = Math.sin(angle) * reach;
    fleeting(
      document.createElement('div'),
      {
        ...dot(3 + Math.random() * 5),
        background: i % 3 ? 'var(--primary)' : 'var(--butter)'
      },
      [
        { opacity: 0, transform: 'translate(0, 0)' },
        { opacity: 1, offset: 0.05 },
        // The sparks sink a little as they fade.
        { opacity: 0, transform: `translate(${dx}px, ${dy + 18}px) scale(0.2)` }
      ],
      timing
    );
  }
}

/**
 * The timer box swells, collapses into its centre and bursts; then `remove` runs and the
 * neighbours slide into the gap. With reduced motion it only removes.
 */
export function implode(box: HTMLElement | null, remove: () => Promise<void>) {
  const still = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
  if (!box?.animate || still) {
    void remove();
    return;
  }
  const rect = box.getBoundingClientRect();
  const ghost = box.cloneNode(true) as HTMLElement;
  ghost.removeAttribute('data-timer');
  ghost.setAttribute('tabindex', '-1');
  fleeting(
    ghost,
    {
      left: `${rect.left}px`,
      top: `${rect.top}px`,
      width: `${rect.width}px`,
      height: `${rect.height}px`
    },
    [
      { transform: 'scale(1)', filter: 'brightness(1)', opacity: 1 },
      { transform: 'scale(1.05)', filter: 'brightness(1.3)', opacity: 1, offset: 0.3 },
      { transform: 'scale(0.04)', filter: 'brightness(2.5)', opacity: 0.6 }
    ],
    { duration: IMPLODE, easing: 'cubic-bezier(0.5, 0, 0.9, 0.4)' }
  );
  box.style.visibility = 'hidden';
  burst(rect.left + rect.width / 2, rect.top + rect.height / 2, IMPLODE - 20);

  setTimeout(async () => {
    const neighbours = [...(box.parentElement?.children ?? [])].filter(
      (el): el is HTMLElement => el !== box && el instanceof HTMLElement
    );
    const before = neighbours.map((el) => el.getBoundingClientRect().left);
    await remove();
    neighbours.forEach((el, i) => {
      const moved = before[i] - el.getBoundingClientRect().left;
      if (moved)
        el.animate([{ transform: `translateX(${moved}px)` }, { transform: 'none' }], {
          duration: 180,
          easing: 'cubic-bezier(0.2, 0, 0, 1)'
        });
    });
  }, IMPLODE);
}
