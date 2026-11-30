<script lang="ts" generics="T">
  import { tick, type Snippet } from 'svelte';
  import { cn } from '$lib/utils';
  import { Icon } from '../icon';

  type Props = {
    items: T[];
    /** Stable key per item (keeps inputs and focus while rows move). */
    key: (item: T) => string;
    /** Spoken name of one row, e.g. "Zutat" (used for the handle label and announcements). */
    itemLabel: string;
    onmove: (from: number, to: number) => void;
    row: Snippet<[T, number]>;
    class?: string;
  };

  let { items, key, itemLabel, onmove, row, class: className }: Props = $props();

  let list: HTMLUListElement | undefined = $state();
  let dragging = $state<number | null>(null);
  let announcement = $state('');

  async function move(from: number, to: number) {
    if (to < 0 || to >= items.length || from === to) return;
    onmove(from, to);
    announcement = `${itemLabel} ${to + 1} von ${items.length}`;
    await tick();
    list?.querySelector<HTMLElement>(`[data-index="${to}"] [data-handle]`)?.focus();
  }

  function onkeydown(event: KeyboardEvent, index: number) {
    if (event.key === 'ArrowUp') move(index, index - 1);
    else if (event.key === 'ArrowDown') move(index, index + 1);
    else return;
    event.preventDefault();
  }

  // Pointer based (mouse and touch): the row under the pointer swaps places live.
  function onpointerdown(event: PointerEvent, index: number) {
    if (event.button !== 0) return;
    event.preventDefault();
    let current = index;
    dragging = index;
    const track = (e: PointerEvent) => {
      const el = document
        .elementFromPoint(e.clientX, e.clientY)
        ?.closest<HTMLElement>('[data-index]');
      if (!el || !list?.contains(el)) return;
      const target = Number(el.dataset.index);
      if (target !== current) {
        onmove(current, target);
        current = target;
        dragging = target;
      }
    };
    const stop = () => {
      window.removeEventListener('pointermove', track);
      window.removeEventListener('pointerup', stop);
      window.removeEventListener('pointercancel', stop);
      dragging = null;
    };
    window.addEventListener('pointermove', track);
    window.addEventListener('pointerup', stop);
    window.addEventListener('pointercancel', stop);
  }
</script>

<ul bind:this={list} class={cn('flex flex-col gap-2', className)}>
  {#each items as item, index (key(item))}
    <li
      data-index={index}
      class={cn(
        'flex items-start gap-2 rounded-md',
        dragging === index && 'bg-primary-soft shadow-md'
      )}
    >
      <button
        type="button"
        data-handle
        aria-label={`${itemLabel} ${index + 1} verschieben. Pfeil hoch oder runter.`}
        class="flex size-11 shrink-0 cursor-grab touch-none items-center justify-center rounded-md text-subtle-foreground hover:bg-muted active:cursor-grabbing"
        onkeydown={(e) => onkeydown(e, index)}
        onpointerdown={(e) => onpointerdown(e, index)}
      >
        <Icon name="grip-vertical" />
      </button>
      <div class="min-w-0 flex-1">{@render row(item, index)}</div>
    </li>
  {/each}
</ul>
<div class="sr-only" role="status" aria-live="polite">{announcement}</div>
