export type WakeLockState = 'active' | 'inactive' | 'unsupported';

/** Keeps the screen on while `enable()` ran. Re-acquires after the tab was hidden. */
export class WakeLock {
  state = $state<WakeLockState>('inactive');
  #sentinel: WakeLockSentinel | null = null;
  #wanted = false;
  #onVisible = () => {
    if (this.#wanted && document.visibilityState === 'visible') void this.#acquire();
  };

  async enable() {
    this.#wanted = true;
    document.addEventListener('visibilitychange', this.#onVisible);
    await this.#acquire();
  }

  async disable() {
    this.#wanted = false;
    document.removeEventListener('visibilitychange', this.#onVisible);
    await this.#sentinel?.release().catch(() => {});
    this.#sentinel = null;
    if (this.state !== 'unsupported') this.state = 'inactive';
  }

  async #acquire() {
    if (!('wakeLock' in navigator)) {
      this.state = 'unsupported';
      return;
    }
    try {
      this.#sentinel = await navigator.wakeLock.request('screen');
      this.state = 'active';
      this.#sentinel.addEventListener('release', () => {
        if (this.#wanted) this.state = 'inactive';
      });
    } catch {
      // Denied (e.g. low battery): the cook view still works, it just says so.
      this.state = 'inactive';
    }
  }
}
