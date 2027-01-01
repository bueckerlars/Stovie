<script module lang="ts">
  import type { Crop } from '$lib/utils/crop';

  export type Selection = Crop & { image: HTMLImageElement };
</script>

<script lang="ts">
  import { SvelteMap } from 'svelte/reactivity';
  import { clampCrop } from '$lib/utils/crop';
  import { Slider } from '../slider';
  import { Stack } from '../stack';
  import { Text } from '../typography';

  /** A round window on a picture that can be zoomed and moved. `selection` is null until it loaded. */
  type Props = { src: string; selection?: Selection | null };

  let { src, selection = $bindable(null) }: Props = $props();

  let image = $state<HTMLImageElement>();
  let width = $state(0);
  let height = $state(0);
  let unreadable = $state(false);
  let zoom = $state(1);
  let x = $state(0);
  let y = $state(0);
  const crop = $derived(clampCrop(width, height, zoom, x, y));

  function loaded() {
    width = image!.naturalWidth;
    height = image!.naturalHeight;
    x = width / 2;
    y = height / 2;
  }

  $effect(() => {
    selection = width ? { image: image!, ...crop } : null;
  });

  /** Moves the picture by screen pixels. */
  function move(dx: number, dy: number, viewport: number) {
    const scale = crop.side / viewport;
    ({ x, y } = clampCrop(width, height, zoom, crop.x - dx * scale, crop.y - dy * scale));
  }

  const zoomTo = (next: number) => (zoom = Math.min(4, Math.max(1, next)));

  // One pointer drags, two pinch.
  const pointers = new SvelteMap<number, { x: number; y: number }>();
  const spread = () => {
    const [a, b] = [...pointers.values()];
    return Math.hypot(a.x - b.x, a.y - b.y);
  };

  function down(event: PointerEvent) {
    (event.currentTarget as Element).setPointerCapture(event.pointerId);
    pointers.set(event.pointerId, { x: event.clientX, y: event.clientY });
  }

  function drag(event: PointerEvent) {
    const last = pointers.get(event.pointerId);
    if (!last) return;
    const before = pointers.size === 2 ? spread() : 0;
    pointers.set(event.pointerId, { x: event.clientX, y: event.clientY });
    if (before) zoomTo(zoom * (spread() / before));
    else move(event.clientX - last.x, event.clientY - last.y, viewportOf(event));
  }

  const viewportOf = (event: Event) => (event.currentTarget as HTMLElement).clientWidth;

  const up = (event: PointerEvent) => pointers.delete(event.pointerId);

  function key(event: KeyboardEvent) {
    const step = {
      ArrowLeft: [-10, 0],
      ArrowRight: [10, 0],
      ArrowUp: [0, -10],
      ArrowDown: [0, 10]
    }[event.key];
    if (!step) return;
    event.preventDefault();
    move(step[0], step[1], viewportOf(event));
  }
</script>

<Stack gap={4} align="center">
  {#if unreadable}
    <Text tone="destructive">Dieses Bild lässt sich nicht öffnen. Nimm JPEG, PNG oder WebP.</Text>
  {/if}
  <!-- svelte-ignore a11y_no_noninteractive_tabindex, a11y_no_noninteractive_element_interactions -->
  <div
    role="application"
    aria-label="Ausschnitt, mit den Pfeiltasten verschieben"
    tabindex="0"
    class="relative size-64 cursor-grab touch-none overflow-hidden rounded-full bg-muted select-none active:cursor-grabbing"
    onpointerdown={down}
    onpointermove={drag}
    onpointerup={up}
    onpointercancel={up}
    onkeydown={key}
    onwheel={(event) => {
      event.preventDefault();
      zoomTo(zoom - event.deltaY / 500);
    }}
  >
    <img
      bind:this={image}
      {src}
      alt=""
      draggable="false"
      onload={loaded}
      onerror={() => (unreadable = true)}
      class="pointer-events-none absolute max-w-none"
      style:width="{(width / crop.side) * 100}%"
      style:left="{(0.5 - crop.x / crop.side) * 100}%"
      style:top="{(0.5 - crop.y / crop.side) * 100}%"
      style:visibility={width ? 'visible' : 'hidden'}
    />
  </div>
  <Slider label="Vergrößerung" min={1} max={4} step={0.01} bind:value={zoom} class="max-w-64" />
</Stack>
