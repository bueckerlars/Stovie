<script lang="ts">
  import { cn } from '$lib/utils';
  import { chipVariants } from '../chip';
  import { Icon } from '../icon';

  type Props = {
    value: string[];
    id?: string;
    placeholder?: string;
    /** Offered while typing. */
    suggestions?: string[];
    class?: string;
  };

  let {
    value = $bindable(),
    id,
    placeholder,
    suggestions = [],
    class: className
  }: Props = $props();

  let draft = $state('');
  /** Index of the highlighted suggestion, -1: Enter takes the typed text. */
  let active = $state(-1);
  let dismissed = $state(false);
  const uid = $props.id();
  const listId = `${uid}-suggestions`;

  const has = (tag: string) => value.some((v) => v.toLowerCase() === tag.toLowerCase());
  const matches = $derived.by(() => {
    const typed = draft.trim().toLowerCase();
    if (!typed || dismissed) return [];
    const found = suggestions.filter((s) => s.toLowerCase().includes(typed) && !has(s));
    // Those starting with the input first.
    const starts = (s: string) => Number(s.toLowerCase().startsWith(typed));
    return found.sort((a, b) => starts(b) - starts(a)).slice(0, 8);
  });
  const open = $derived(matches.length > 0);

  function pick(tag: string) {
    draft = tag;
    add();
  }

  function add() {
    // Commas split too, so pasting "Backen, Süß" gives two tags.
    const tags = draft
      .split(',')
      .map((t) => t.trim())
      .filter(Boolean);
    draft = '';
    active = -1;
    for (const tag of tags) {
      if (!has(tag)) value = [...value, tag];
    }
  }
</script>

<div
  class={cn(
    'flex min-h-11 w-full flex-wrap items-center gap-2 rounded-md border border-input bg-card px-2 py-1.5',
    className
  )}
>
  {#each value as tag (tag)}
    <span class={cn(chipVariants({ variant: 'selected' }), 'pr-1.5')}>
      {tag}
      <button
        type="button"
        aria-label={`Tag ${tag} entfernen`}
        class="flex size-6 items-center justify-center rounded-full hover:bg-card"
        onclick={() => (value = value.filter((v) => v !== tag))}
      >
        <Icon name="x" size="sm" />
      </button>
    </span>
  {/each}
  <input
    {id}
    role="combobox"
    autocomplete="off"
    aria-autocomplete="list"
    aria-expanded={open}
    aria-controls={listId}
    aria-activedescendant={open && active >= 0 ? `${listId}-${active}` : undefined}
    {placeholder}
    bind:value={draft}
    class="h-8 min-w-32 flex-1 bg-transparent px-1.5 text-body text-foreground placeholder:text-muted-foreground"
    oninput={() => {
      active = -1;
      dismissed = false;
    }}
    onkeydown={(e) => {
      if (open && (e.key === 'ArrowDown' || e.key === 'ArrowUp')) {
        e.preventDefault();
        const step = e.key === 'ArrowDown' ? 1 : -1;
        // -1 (the typed text) is one stop of the cycle.
        active = ((active + 1 + step + matches.length + 1) % (matches.length + 1)) - 1;
      } else if (open && e.key === 'Escape') {
        e.preventDefault();
        e.stopPropagation();
        dismissed = true;
      } else if (e.key === 'Enter' && open && active >= 0) {
        e.preventDefault();
        pick(matches[active]);
      } else if (e.key === 'Enter' || e.key === ',') {
        e.preventDefault();
        add();
      } else if (e.key === 'Backspace' && !draft && value.length > 0) {
        value = value.slice(0, -1);
      }
    }}
    onblur={add}
  />
  <!-- In the flow on purpose: a floating list is cut off by the surrounding card. -->
  <ul
    id={listId}
    role="listbox"
    aria-label="Vorschläge"
    class={cn('max-h-60 basis-full overflow-y-auto border-t border-input pt-1', !open && 'hidden')}
  >
    {#each matches as match, i (match)}
      <!-- Focus stays in the input, which handles the keys. -->
      <!-- svelte-ignore a11y_click_events_have_key_events -->
      <li
        id={`${listId}-${i}`}
        role="option"
        aria-selected={i === active}
        class={cn(
          'cursor-pointer rounded-sm px-1.5 py-2 text-body text-foreground hover:bg-primary-soft hover:text-primary-soft-foreground',
          i === active && 'bg-primary-soft text-primary-soft-foreground'
        )}
        onpointerdown={(e) => e.preventDefault()}
        onclick={() => pick(match)}
      >
        {match}
      </li>
    {/each}
  </ul>
</div>
