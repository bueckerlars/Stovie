/**
 * Keeps `--keyboard` at the height the on-screen keyboard covers. iOS lays the keyboard over fixed
 * elements; Android resizes the page instead (`interactive-widget` in app.html), so it stays 0 there.
 */
export function trackKeyboard(): (() => void) | undefined {
  const view = window.visualViewport;
  if (!view) return;
  const update = () => {
    // A pinch zoom shrinks the visual viewport too.
    const covered = view.scale > 1.01 ? 0 : window.innerHeight - view.height - view.offsetTop;
    document.documentElement.style.setProperty('--keyboard', `${Math.max(0, covered)}px`);
  };
  view.addEventListener('resize', update);
  view.addEventListener('scroll', update);
  return () => {
    view.removeEventListener('resize', update);
    view.removeEventListener('scroll', update);
  };
}
