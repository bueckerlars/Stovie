<script lang="ts">
  import { cn } from '$lib/utils';
  import { Icon } from '../icon';

  type Props = {
    label: string;
    accept?: string;
    multiple?: boolean;
    disabled?: boolean;
    onfiles: (files: File[]) => void;
    class?: string;
    /** Icon-only square; the label stays as the accessible name. */
    compact?: boolean;
    /** Opens the camera on phones (`environment`: the back camera). */
    capture?: 'user' | 'environment';
  };

  let {
    label,
    accept = 'image/*',
    multiple = false,
    disabled,
    onfiles,
    class: className,
    compact = false,
    capture
  }: Props = $props();

  let over = $state(false);
  let input: HTMLInputElement | undefined = $state();

  function take(list: FileList | null) {
    if (list && list.length > 0) onfiles(Array.from(list));
  }
</script>

<!-- A real file input (visually hidden, keyboard reachable) inside the label: click, Enter and drop all work. -->
<label
  title={compact ? label : undefined}
  class={cn(
    'flex min-h-24 cursor-pointer flex-col items-center justify-center gap-1 rounded-md border-2 border-dashed border-input bg-card px-4 py-5 text-center text-body-sm font-semibold text-muted-foreground has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-offset-2 has-[:focus-visible]:outline-ring',
    compact && 'size-11 min-h-0 shrink-0 border px-0 py-0',
    over && 'border-primary bg-primary-soft text-primary-soft-foreground',
    disabled && 'pointer-events-none opacity-50',
    className
  )}
  ondragover={(e) => {
    e.preventDefault();
    over = true;
  }}
  ondragleave={() => (over = false)}
  ondrop={(e) => {
    e.preventDefault();
    over = false;
    take(e.dataTransfer?.files ?? null);
  }}
>
  <Icon name="image-plus" />
  <span class={compact ? 'sr-only' : undefined}>{label}</span>
  <input
    bind:this={input}
    type="file"
    class="sr-only"
    {accept}
    {multiple}
    {disabled}
    {capture}
    onchange={() => {
      take(input?.files ?? null);
      if (input) input.value = '';
    }}
  />
</label>
