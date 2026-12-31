<script lang="ts">
  import { cn } from '$lib/utils';
  import { chipVariants } from '../chip';
  import { Icon } from '../icon';
  import { SuggestionList, Suggestions, type Suggest } from '../suggestions';

  type Props = {
    value: string[];
    id?: string;
    placeholder?: string;
    /** What one entry is, for the "entfernen" buttons. */
    itemLabel?: string;
    /** Offered while typing. */
    suggestions?: string[];
    /** Asked while typing, instead of `suggestions`. */
    suggest?: Suggest;
    'aria-describedby'?: string;
    class?: string;
  };

  let {
    value = $bindable(),
    id,
    placeholder,
    itemLabel = 'Tag',
    suggestions = [],
    suggest,
    'aria-describedby': describedby,
    class: className
  }: Props = $props();

  let draft = $state('');
  let box = $state<HTMLDivElement | null>(null);
  const uid = $props.id();

  const has = (tag: string) => value.some((v) => v.toLowerCase() === tag.toLowerCase());
  const list = new Suggestions(
    `${uid}-suggestions`,
    (fetched) => {
      const typed = draft.trim().toLowerCase();
      if (!typed) return [];
      if (suggest) return fetched.filter((s) => !has(s));
      const found = suggestions.filter((s) => s.toLowerCase().includes(typed) && !has(s));
      // Those starting with the input first.
      const starts = (s: string) => Number(s.toLowerCase().startsWith(typed));
      return found.sort((a, b) => starts(b) - starts(a)).slice(0, 8);
    },
    (tag) => {
      draft = tag;
      add();
    }
  );

  function add() {
    // Commas split too, so pasting "Backen, Süß" gives two tags.
    const tags = draft
      .split(',')
      .map((t) => t.trim())
      .filter(Boolean);
    draft = '';
    list.close();
    for (const tag of tags) {
      if (!has(tag)) value = [...value, tag];
    }
  }
</script>

<div
  bind:this={box}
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
        aria-label={`${itemLabel} ${tag} entfernen`}
        class="flex size-6 items-center justify-center rounded-full hover:bg-card"
        onclick={() => (value = value.filter((v) => v !== tag))}
      >
        <Icon name="x" size="sm" />
      </button>
    </span>
  {/each}
  <input
    {id}
    {...list.aria}
    aria-describedby={describedby}
    {placeholder}
    bind:value={draft}
    class="h-8 min-w-32 flex-1 bg-transparent px-1.5 text-body text-foreground placeholder:text-muted-foreground"
    oninput={() => list.typed(draft, suggest)}
    onpaste={(e) => {
      // A single-line input drops line breaks, which would join the lines of a pasted list.
      const text = e.clipboardData?.getData('text') ?? '';
      if (!/[\r\n]/.test(text.trim())) return;
      e.preventDefault();
      draft = `${draft},${text.replace(/[\r\n]+/g, ',')}`;
      add();
    }}
    onkeydown={(e) => {
      if (list.keydown(e)) return;
      if (e.key === 'Enter' || e.key === ',') {
        e.preventDefault();
        add();
      } else if (e.key === 'Backspace' && !draft && value.length > 0) {
        value = value.slice(0, -1);
      }
    }}
    onblur={add}
  />
</div>
<SuggestionList {list} anchor={box} />
