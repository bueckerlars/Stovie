<script lang="ts">
  import type { HTMLInputAttributes } from 'svelte/elements';
  import { cn, type WithElementRef } from '$lib/utils';
  import { SuggestionList, Suggestions, type Suggest } from '../suggestions';

  type Props = WithElementRef<HTMLInputAttributes, HTMLInputElement> & {
    /** Makes it a combobox: asked while typing, the typed text always stays possible. */
    suggest?: Suggest;
  };

  let {
    class: className,
    ref = $bindable(null),
    value = $bindable(),
    suggest,
    ...rest
  }: Props = $props();

  const uid = $props.id();
  const list = new Suggestions(
    `${uid}-suggestions`,
    (fetched) => fetched.filter((s) => s !== value),
    (item) => (value = item)
  );
  const combobox = $derived(
    suggest && {
      ...list.aria,
      oninput: () => list.typed(String(value ?? ''), suggest),
      onkeydown: (e: KeyboardEvent) => void list.keydown(e),
      onblur: () => list.close()
    }
  );
</script>

<input
  bind:this={ref}
  bind:value
  class={cn(
    'h-11 w-full rounded-md border border-input bg-card px-3.5 text-body text-foreground placeholder:text-muted-foreground disabled:cursor-not-allowed disabled:opacity-50 aria-invalid:border-destructive',
    className
  )}
  {...rest}
  {...combobox}
/>
{#if suggest}<SuggestionList {list} anchor={ref} />{/if}
