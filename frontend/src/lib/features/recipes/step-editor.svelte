<script lang="ts">
  import { Button } from '$lib/components/ui/button';
  import {
    DropdownMenu,
    DropdownMenuContent,
    DropdownMenuItem,
    DropdownMenuTrigger
  } from '$lib/components/ui/dropdown-menu';
  import { Dropzone } from '$lib/components/ui/dropzone';
  import { Icon } from '$lib/components/ui/icon';
  import { Image } from '$lib/components/ui/image';
  import { Sortable } from '$lib/components/ui/sortable';
  import { Stack } from '$lib/components/ui/stack';
  import { Textarea } from '$lib/components/ui/textarea';
  import { moveItem } from '$lib/utils/move';
  import { matchIngredients } from './cook';
  import { newId, type Row, type StepRow } from './form-model';
  import StepIngredients from './step-ingredients.svelte';
  import { downscale } from '$lib/utils/image-resize';

  type Props = { steps: StepRow[]; rows: Row[]; title: string };

  let { steps = $bindable(), rows, title }: Props = $props();

  const ingredients = $derived.by(() => {
    let group: string | null = null;
    return rows.flatMap((row) => {
      if (row.kind === 'group') group = row.title.trim() || null;
      return row.kind === 'ingredient' && row.name.trim()
        ? [{ id: row.id, name: row.name, group }]
        : [];
    });
  });
  const matches = $derived(
    matchIngredients(
      steps.map((s) => s.text),
      ingredients,
      title
    )
  );
  const autoIds = (i: number) =>
    ingredients.filter((_, n) => matches[i]?.[n]).map((line) => line.id);

  async function pick(step: StepRow, file: File) {
    const blob = await downscale(file);
    step.image = { url: URL.createObjectURL(blob), blob };
  }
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
        <Stack gap={1} class="min-w-0 flex-1">
          <Textarea bind:value={step.text} aria-label={`Schritt ${index + 1}`} rows={2} />
          {#if ingredients.length}
            <StepIngredients
              bind:step={steps[index]}
              number={index + 1}
              {rows}
              auto={autoIds(index)}
            />
          {/if}
        </Stack>
        <!-- Both actions share one narrow column, so a step is no taller with or without an image. -->
        <Stack gap={1} align="center">
          {#if step.image}
            <DropdownMenu>
              <DropdownMenuTrigger>
                {#snippet child({ props })}
                  <Button
                    variant="ghost"
                    size="icon"
                    class="overflow-hidden p-0"
                    aria-label={`Bild zu Schritt ${index + 1} ansehen oder entfernen`}
                    {...props}
                  >
                    <Image src={step.image?.url} alt="" class="size-11 rounded-md" />
                  </Button>
                {/snippet}
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end">
                <Image
                  src={step.image.url}
                  alt={`Bild zu Schritt ${index + 1}`}
                  class="w-64 rounded-md"
                />
                <DropdownMenuItem onSelect={() => (step.image = undefined)}>
                  <Icon name="trash" class="text-muted-foreground" />Bild entfernen
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          {:else}
            <Dropzone
              compact
              label={`Bild zu Schritt ${index + 1} (optional)`}
              onfiles={(files) => void pick(step, files[0])}
            />
          {/if}
          <Button
            variant="ghost"
            size="icon"
            aria-label={`Schritt ${index + 1} entfernen`}
            onclick={() => (steps = steps.filter((s) => s.id !== step.id))}
          >
            <Icon name="trash" />
          </Button>
        </Stack>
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
