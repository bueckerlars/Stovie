type Box = Pick<DOMRect, 'left' | 'top' | 'width' | 'height'>;

/**
 * Path of the surface from the popup to the timer box. Sideways motion and size settle before the
 * fall does, which bends the path into an arc. Neither overshoots: the box sits at the screen edge.
 */
export function flight(from: Box, to: Box, steps = 40): Keyframe[] {
  const mix = (a: number, b: number, p: number) => a + (b - a) * p;
  return Array.from({ length: steps + 1 }, (_, i) => {
    const t = i / steps;
    const side = 1 - (1 - t) ** 3;
    const fall = t * t * (3 - 2 * t);
    // Centres, so that the shrinking surface does not drift.
    const x = mix(from.left + from.width / 2, to.left + to.width / 2, side);
    const y = mix(from.top + from.height / 2, to.top + to.height / 2, fall);
    const width = mix(from.width, to.width, side);
    const height = mix(from.height, to.height, side);
    return {
      transform: `translate(${x - width / 2}px, ${y - height / 2}px)`,
      width: `${width}px`,
      height: `${height}px`
    };
  });
}

/**
 * Turns `popup` into the element `render` returns, using a view transition for the picture of both.
 * Without browser support, or with reduced motion, it only renders.
 */
export function flyToTimer(popup: HTMLElement | null, render: () => Promise<HTMLElement | null>) {
  const still = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
  if (!popup || still || !document.startViewTransition) {
    void render();
    return;
  }
  const from = popup.getBoundingClientRect();
  let box: HTMLElement | null = null;
  let path: Animation | undefined;
  popup.style.viewTransitionName = 'new-timer';
  document.documentElement.dataset.vt = 'timer';
  const transition = document.startViewTransition(async () => {
    popup.style.viewTransitionName = '';
    popup.style.display = 'none';
    box = await render();
    box?.scrollIntoView({ block: 'nearest', inline: 'nearest' });
    if (box) box.style.viewTransitionName = 'new-timer';
  });
  void transition.ready.then(
    () => {
      if (!box) return;
      path = document.documentElement.animate(flight(from, box.getBoundingClientRect()), {
        duration: 300,
        easing: 'linear',
        fill: 'both',
        pseudoElement: '::view-transition-group(new-timer)'
      });
    },
    () => {} // Skipped transition: the timer is already there.
  );
  void transition.finished.finally(() => {
    // Filling animations on a pseudo element would pile up and affect the next flight.
    path?.cancel();
    delete document.documentElement.dataset.vt;
    if (!box) return;
    box.style.viewTransitionName = '';
    // A short glint confirms where it landed.
    box.animate?.(
      [
        { boxShadow: 'inset 0 0 0 2px var(--primary)' },
        { boxShadow: 'inset 0 0 0 2px transparent' }
      ],
      { duration: 350, easing: 'ease-out' }
    );
  });
}
