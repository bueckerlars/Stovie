<script lang="ts">
  import { Button } from '$lib/components/ui/button';
  import { Icon } from '$lib/components/ui/icon';
  import { Sortable } from '$lib/components/ui/sortable';
  import { Stack } from '$lib/components/ui/stack';
  import { Textarea } from '$lib/components/ui/textarea';
  import { moveItem } from '$lib/utils/move';
  import { newId, type StepRow } from './form-model';

  type Props = { steps: StepRow[] };

  let { steps = $bindable() }: Props = $props();
</script>

<Stack gap={4}>
  <Sortable
    items={steps}
    key={(step) => step.id}
    itemLabel="Schritt"
    onmove={(from, to) => (steps = moveItem(steps, from, to))}
  >
    {#snippet row(step, index)}
      <Stack direction="row" gap={2} align="start">
        <span
          class="mt-2.5 flex size-7 shrink-0 items-center justify-center rounded-full bg-primary-soft text-label text-primary-soft-foreground"
          aria-hidden="true"
        >
          {index + 1}
        </span>
        <Textarea bind:value={step.text} aria-label={`Schritt ${index + 1}`} rows={2} />
        <Button
          variant="ghost"
          size="icon"
          aria-label={`Schritt ${index + 1} entfernen`}
          onclick={() => (steps = steps.filter((s) => s.id !== step.id))}
        >
          <Icon name="trash" />
        </Button>
      </Stack>
    {/snippet}
  </Sortable>
  <Stack direction="row">
    <Button
      variant="outline"
      size="sm"
      onclick={() => (steps = [...steps, { id: newId(), text: '' }])}
    >
      <Icon name="plus" size="sm" />Schritt hinzufügen
    </Button>
  </Stack>
</Stack>
