<script lang="ts">
  import { cn } from '$lib/utils';
  import { chipVariants } from '../chip';
  import { Icon } from '../icon';

  type Props = {
    value: string[];
    id?: string;
    placeholder?: string;
    /** Offered while typing (native datalist). */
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
  const listId = $derived(id ? `${id}-suggestions` : undefined);

  function add() {
    // Commas split too, so pasting "Backen, Süß" gives two tags.
    const tags = draft
      .split(',')
      .map((t) => t.trim())
      .filter(Boolean);
    draft = '';
    for (const tag of tags) {
      if (!value.some((v) => v.toLowerCase() === tag.toLowerCase())) value = [...value, tag];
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
    list={listId}
    {placeholder}
    bind:value={draft}
    class="h-8 min-w-32 flex-1 bg-transparent px-1.5 text-body text-foreground placeholder:text-muted-foreground"
    onkeydown={(e) => {
      if (e.key === 'Enter' || e.key === ',') {
        e.preventDefault();
        add();
      } else if (e.key === 'Backspace' && !draft && value.length > 0) {
        value = value.slice(0, -1);
      }
    }}
    onblur={add}
  />
  {#if listId}
    <datalist id={listId}>
      {#each suggestions as s (s)}<option value={s}></option>{/each}
    </datalist>
  {/if}
</div>
