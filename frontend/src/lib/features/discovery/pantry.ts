/** The typed ingredients survive leaving the page, per user and only in this tab. */
const key = (userId: string | undefined) => `stovie.pantry.${userId ?? ''}`;

export function loadPantry(userId: string | undefined): string[] {
  try {
    const stored: unknown = JSON.parse(sessionStorage.getItem(key(userId)) ?? '[]');
    return Array.isArray(stored) ? stored.filter((x) => typeof x === 'string') : [];
  } catch {
    return [];
  }
}

export function savePantry(userId: string | undefined, pantry: string[]) {
  try {
    sessionStorage.setItem(key(userId), JSON.stringify(pantry));
  } catch {
    // Storage blocked or full: the page works without.
  }
}
