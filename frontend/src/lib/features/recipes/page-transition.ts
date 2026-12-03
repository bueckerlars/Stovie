import type { onNavigate } from '$app/navigation';
import { tick } from 'svelte';

type OnNavigate = Parameters<Parameters<typeof onNavigate>[0]>[0];

const COLLECTIONS = ['/', '/favoriten'];
const RECIPE = /^\/recipes\/(?!new$)[^/]+$/;

/** Whether a navigation enters or leaves the cook view of the recipe it is on. */
export function cooking(from: string, to: string): 'start' | 'stop' | null {
  if (to === `${from}/cook`) return 'start';
  if (from === `${to}/cook`) return 'stop';
  return null;
}

/** The cook view opens as a circle out of "Kochen starten" and closes back into it. */
function cookTransition(
  navigation: OnNavigate,
  way: 'start' | 'stop',
  recipe: string
): Promise<void> {
  const button = () =>
    document.querySelector<HTMLElement>(`a[href^="${recipe}/cook"]:not([aria-label])`);
  const centre = (el: HTMLElement | null) => {
    const rect = el?.getBoundingClientRect();
    return rect
      ? { x: rect.left + rect.width / 2, y: rect.top + rect.height / 2 }
      : { x: window.innerWidth / 2, y: window.innerHeight / 2 };
  };
  let origin = centre(way === 'start' ? button() : null);

  return new Promise((resolve) => {
    document.documentElement.dataset.vt = `cook-${way}`;
    const transition = document.startViewTransition(async () => {
      resolve();
      await navigation.complete;
      const ready = await appear(() =>
        way === 'start' ? document.querySelector<HTMLElement>('[data-cook]') : button()
      );
      if (way === 'stop') {
        ready?.scrollIntoView({ block: 'nearest' });
        origin = centre(ready);
      }
    });
    void transition.ready.then(
      () => {
        const { x, y } = origin;
        const full = Math.hypot(
          Math.max(x, window.innerWidth - x),
          Math.max(y, window.innerHeight - y)
        );
        const circles = [`circle(0px at ${x}px ${y}px)`, `circle(${full}px at ${x}px ${y}px)`];
        const timing = {
          duration: 420,
          easing: 'cubic-bezier(0.4, 0, 0.2, 1)',
          fill: 'both'
        } as const;
        const reveal = document.documentElement.animate(
          { clipPath: way === 'start' ? circles : [...circles].reverse() },
          {
            ...timing,
            pseudoElement: `::view-transition-${way === 'start' ? 'new' : 'old'}(root)`
          }
        );
        // The page underneath steps back, which gives the circle some depth.
        const depth = [
          { transform: 'scale(1)', filter: 'brightness(1)' },
          { transform: 'scale(0.96)', filter: 'brightness(0.6)' }
        ];
        const back = document.documentElement.animate(way === 'start' ? depth : depth.reverse(), {
          ...timing,
          pseudoElement: `::view-transition-${way === 'start' ? 'old' : 'new'}(root)`
        });
        void transition.finished.finally(() => {
          reveal.cancel();
          back.cancel();
        });
      },
      () => {} // Skipped transition: the page has changed anyway.
    );
    void transition.finished.finally(() => delete document.documentElement.dataset.vt);
  });
}

type Parts = { box: string; image: string };
const PAGE: Parts = { box: '[data-recipe-page]', image: '[data-recipe-image]' };

/** Which way a navigation goes between a collection and a recipe, if it does. */
export function direction(from: string, to: string): 'open' | 'close' | null {
  if (COLLECTIONS.includes(from) && RECIPE.test(to)) return 'open';
  if (RECIPE.test(from) && COLLECTIONS.includes(to)) return 'close';
  return null;
}

function card(path: string): HTMLElement | null {
  return (
    document.querySelector(`a[href="${path}"]`)?.closest<HTMLElement>('[data-recipe-card]') ?? null
  );
}

/** Resolves once `find` sees something: both pages load their data after the navigation. */
function appear(find: () => HTMLElement | null, timeout = 800): Promise<HTMLElement | null> {
  return new Promise((resolve) => {
    const done = () => {
      observer.disconnect();
      clearTimeout(timer);
      resolve(find());
    };
    const observer = new MutationObserver(() => find() && done());
    const timer = setTimeout(done, timeout);
    observer.observe(document.body, { childList: true, subtree: true });
    if (find()) done();
  });
}

function name(box: HTMLElement | null, parts: Parts, on: boolean) {
  const image = box?.querySelector<HTMLElement>(parts.image);
  if (box) box.style.viewTransitionName = on ? 'recipe-box' : '';
  if (image) image.style.viewTransitionName = on ? 'recipe-image' : '';
}

/** For `onNavigate`: a recipe card grows into its page and shrinks back into the collection. */
export function recipeTransition(navigation: OnNavigate): Promise<void> | undefined {
  const from = navigation.from?.url.pathname;
  const to = navigation.to?.url.pathname;
  const still = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
  if (!from || !to || still || !document.startViewTransition) return;
  const cook = cooking(from, to);
  if (cook) return cookTransition(navigation, cook, cook === 'start' ? from : to);
  const way = direction(from, to);
  if (!way) return;

  const cardParts: Parts = { box: '[data-recipe-card]', image: '[data-recipe-image]' };
  const old = way === 'open' ? card(to) : document.querySelector<HTMLElement>(PAGE.box);
  if (!old) return;
  const oldParts = way === 'open' ? cardParts : PAGE;
  const newParts = way === 'open' ? PAGE : cardParts;

  return new Promise((resolve) => {
    let next: HTMLElement | null = null;
    name(old, oldParts, true);
    document.documentElement.dataset.vt = 'page';
    const transition = document.startViewTransition(async () => {
      name(old, oldParts, false);
      resolve();
      await navigation.complete;
      next = await appear(() =>
        way === 'open' ? document.querySelector<HTMLElement>(PAGE.box) : card(from)
      );
      name(next, newParts, true);
    });
    void transition.finished.finally(() => {
      name(next, newParts, false);
      delete document.documentElement.dataset.vt;
    });
  });
}

/**
 * The parts of a card move on their own: only the surface changes its shape, while picture, texts
 * and heart keep their proportions.
 */
const CARD_PARTS = {
  surface: '',
  image: '[data-recipe-image]',
  title: '[data-card-title]',
  meta: '[data-card-meta]',
  heart: 'button[aria-pressed]'
};

/**
 * Names the cards on screen or one screen away, plus those in `also`, so that a card leaving or
 * entering the screen travels there instead of fading on the spot. Returns the named ids.
 */
function nameCards(on: boolean, also = new Set<string>()) {
  const named = new Set<string>();
  for (const card of document.querySelectorAll<HTMLElement>('[data-recipe-card]')) {
    const id = cardId(card);
    const rect = card.getBoundingClientRect();
    const near = rect.bottom > -window.innerHeight && rect.top < 2 * window.innerHeight;
    const show = on && id && (near || also.has(id));
    if (show) named.add(id);
    for (const [part, selector] of Object.entries(CARD_PARTS)) {
      const el = selector ? card.querySelector<HTMLElement>(selector) : card;
      if (!el) continue;
      el.style.viewTransitionName = show ? `card-${part}-${id}` : '';
      el.style.setProperty('view-transition-class', show ? `card-${part}` : '');
    }
  }
  return named;
}

const cardId = (card: HTMLElement) =>
  card.querySelector('a[href^="/recipes/"]')?.getAttribute('href')?.split('/').at(-1);

/** When scrolled down, keeps the topmost visible card where it was across the layout change. */
function holdScroll(): () => void {
  if (!window.scrollY) return () => {};
  const cards = () => [...document.querySelectorAll<HTMLElement>('[data-recipe-card]')];
  const first = cards().find((c) => c.getBoundingClientRect().bottom > 0);
  if (!first) return () => {};
  const id = cardId(first);
  const top = first.getBoundingClientRect().top;
  return () => {
    const same = cards().find((c) => cardId(c) === id);
    if (same) window.scrollBy(0, same.getBoundingClientRect().top - top);
  };
}
/** Runs `change` (grid <-> list) with every card morphing from its old shape into the new one. */
export function morphCards(to: 'grid' | 'list', change: () => void) {
  const still = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
  if (still || !document.startViewTransition) return change();
  const before = nameCards(true);
  const restore = holdScroll();
  document.documentElement.dataset.vt = `cards-${to}`;
  const transition = document.startViewTransition(async () => {
    change();
    await tick();
    restore();
    nameCards(true, before);
  });
  void transition.finished.finally(() => {
    nameCards(false);
    delete document.documentElement.dataset.vt;
  });
}
