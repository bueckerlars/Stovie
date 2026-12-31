<script lang="ts">
  import { cn } from '$lib/utils';
  import { Popover, PopoverContent } from '../popover';
  import type { Suggestions } from './suggestions.svelte';

  type Props = { list: Suggestions; anchor: HTMLElement | null };

  let { list, anchor }: Props = $props();
</script>

<!-- A popover floats over the layout and is not cut off by cards; focus stays in the input. -->
<Popover open={list.open}>
  <PopoverContent
    customAnchor={anchor}
    trapFocus={false}
    onOpenAutoFocus={(e) => e.preventDefault()}
    onCloseAutoFocus={(e) => e.preventDefault()}
    onInteractOutside={(e) => {
      if (!anchor?.contains(e.target as Node)) list.close();
    }}
    class="w-(--bits-popover-anchor-width) p-1"
  >
    <ul id={list.listId} role="listbox" aria-label="Vorschläge" class="max-h-60 overflow-y-auto">
      {#each list.items as item, i (item)}
        <!-- Focus stays in the input, which handles the keys. -->
        <!-- svelte-ignore a11y_click_events_have_key_events -->
        <li
          id={list.optionId(i)}
          role="option"
          aria-selected={i === list.active}
          class={cn(
            'cursor-pointer rounded-sm px-1.5 py-2 text-body text-foreground hover:bg-primary-soft hover:text-primary-soft-foreground',
            i === list.active && 'bg-primary-soft text-primary-soft-foreground'
          )}
          onpointerdown={(e) => e.preventDefault()}
          onclick={() => list.pick(item)}
        >
          {item}
        </li>
      {/each}
    </ul>
  </PopoverContent>
</Popover>
