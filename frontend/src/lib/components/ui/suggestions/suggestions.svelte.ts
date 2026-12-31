/** Asks for suggestions, e.g. from the server. */
export type Suggest = (typed: string) => Promise<string[]>;

const PAUSE_MS = 150;

/** State and keyboard handling of a combobox whose list only suggests: focus stays in the input. */
export class Suggestions {
  /** Index of the highlighted suggestion, -1: Enter takes the typed text. */
  active = $state(-1);
  dismissed = $state(false);
  #fetched = $state.raw<string[]>([]);
  #timer: ReturnType<typeof setTimeout> | undefined;
  #items: (fetched: string[]) => string[];
  readonly #listId: string;
  readonly pick: (item: string) => void;
  items = $derived.by(() => (this.dismissed ? [] : this.#items(this.#fetched)));
  open = $derived.by(() => this.items.length > 0);

  constructor(
    listId: string,
    /** What to offer, given what the last `load` brought. */
    items: (fetched: string[]) => string[],
    pick: (item: string) => void
  ) {
    this.#listId = listId;
    this.#items = items;
    this.pick = (item) => {
      this.close();
      pick(item);
    };
  }

  /** Attributes for the input. */
  get aria() {
    return {
      role: 'combobox' as const,
      autocomplete: 'off' as const,
      'aria-autocomplete': 'list' as const,
      'aria-expanded': this.open,
      'aria-controls': this.open ? this.#listId : undefined,
      'aria-activedescendant':
        this.open && this.active >= 0 ? this.optionId(this.active) : undefined
    };
  }

  get listId() {
    return this.#listId;
  }

  optionId(index: number) {
    return `${this.#listId}-${index}`;
  }

  /** Call when the text changed. Failures just suggest nothing. */
  typed(text: string, suggest?: Suggest) {
    this.active = -1;
    this.dismissed = false;
    clearTimeout(this.#timer);
    if (!suggest) return;
    if (!text.trim()) {
      this.#fetched = [];
      return;
    }
    const timer = setTimeout(async () => {
      const found = await suggest(text.trim()).catch(() => []);
      if (timer !== this.#timer) return; // typed on, or closed
      this.active = -1;
      this.#fetched = found;
    }, PAUSE_MS);
    this.#timer = timer;
  }

  close() {
    clearTimeout(this.#timer);
    this.#timer = undefined;
    this.#fetched = [];
    this.active = -1;
    this.dismissed = true;
  }

  /** True when the key was meant for the list. */
  keydown(e: KeyboardEvent): boolean {
    if (!this.open) return false;
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      const step = e.key === 'ArrowDown' ? 1 : -1;
      const stops = this.items.length + 1; // -1 (the typed text) is one stop of the cycle
      this.active = ((this.active + 1 + step + stops) % stops) - 1;
    } else if (e.key === 'Escape') {
      e.stopPropagation();
      this.close();
    } else if (e.key === 'Enter' && this.active >= 0) {
      this.pick(this.items[this.active]);
    } else {
      return false;
    }
    e.preventDefault();
    return true;
  }
}
