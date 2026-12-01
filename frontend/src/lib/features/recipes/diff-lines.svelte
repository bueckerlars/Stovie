<script lang="ts">
  import { Stack } from '$lib/components/ui/stack';
  import type { DiffLine } from '$lib/utils/line-diff';

  type Props = { lines: DiffLine[]; label: string };

  let { lines, label }: Props = $props();

  const marks = { add: '+', remove: '−', same: '' } as const;
  const words = { add: 'Neu: ', remove: 'Entfernt: ', same: '' } as const;
  const tones = {
    add: 'bg-herb-soft text-herb-soft-foreground',
    remove: 'bg-muted text-destructive',
    same: 'text-muted-foreground'
  } as const;
</script>

<!-- Markers (+/−) and screen reader words carry the meaning, colour only supports it. -->
<Stack as="ul" gap={0} aria-label={label} class="overflow-hidden rounded-md border border-border">
  {#each lines as line, i (i)}
    <li class="flex gap-2 px-3 py-1.5 text-body-sm {tones[line.kind]}">
      <span class="w-3 shrink-0 text-center font-semibold" aria-hidden="true">
        {marks[line.kind]}
      </span>
      <span class="min-w-0 whitespace-pre-line">
        {#if words[line.kind]}<span class="sr-only">{words[line.kind]}</span>{/if}{line.text}
      </span>
    </li>
  {/each}
</Stack>
