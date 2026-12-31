<script lang="ts">
  import { api } from '$lib/api';
  import { Button } from '$lib/components/ui/button';
  import { Icon } from '$lib/components/ui/icon';
  import { Input } from '$lib/components/ui/input';
  import { Sortable } from '$lib/components/ui/sortable';
  import { Stack } from '$lib/components/ui/stack';
  import { Textarea } from '$lib/components/ui/textarea';
  import { Text } from '$lib/components/ui/typography';
  import { FormField } from '$lib/components/patterns';
  import { moveItem } from '$lib/utils/move';
  import { groupRow, ingredientRow, parsedToRows, type Row } from './form-model';

  type Props = { rows: Row[]; error?: string };

  let { rows = $bindable(), error }: Props = $props();

  let quick = $state('');
  let bulkOpen = $state(false);
  let bulk = $state('');
  let parsing = $state(false);
  /** Enter can be pressed again while the parser still runs: keep the lines in order. */
  let queue: Promise<void> = Promise.resolve();

  /** One line per ingredient; the server splits quantity, unit, name and note. */
  async function addLines(lines: string[]) {
    const clean = lines.map((l) => l.trim()).filter(Boolean);
    if (clean.length === 0) return;
    parsing = true;
    try {
      rows = [...rows, ...parsedToRows((await api.ingredients.parse(clean)).items)];
    } catch {
      // Parser unreachable: keep what was typed as plain names, the person can correct them.
      rows = [...rows, ...clean.map((name) => ingredientRow({ name }))];
    } finally {
      parsing = false;
    }
  }

  const remove = (id: string) => (rows = rows.filter((r) => r.id !== id));
</script>

<Stack gap={4}>
  <Sortable
    items={rows}
    key={(row) => row.id}
    itemLabel="Zutat"
    onmove={(from, to) => (rows = moveItem(rows, from, to))}
  >
    {#snippet row(item, index)}
      {#if item.kind === 'group'}
        <Stack direction="row" gap={2} align="center">
          <Input
            bind:value={item.title}
            aria-label={`Gruppenname, Zeile ${index + 1}`}
            placeholder="Gruppe, z. B. Für den Teig"
            class="font-semibold"
          />
          <Button
            variant="ghost"
            size="icon"
            aria-label="Gruppe entfernen"
            onclick={() => remove(item.id)}
          >
            <Icon name="trash" />
          </Button>
        </Stack>
      {:else}
        <Stack direction="row" gap={2} align="start">
          <div
            class="grid min-w-0 flex-1 grid-cols-[4.5rem_1fr] gap-2 sm:grid-cols-[5rem_6rem_1fr_1fr]"
          >
            <Input
              bind:value={item.quantity}
              aria-label={`Menge, Zeile ${index + 1}`}
              placeholder="Menge"
              inputmode="decimal"
            />
            <Input
              bind:value={item.unit}
              aria-label={`Einheit, Zeile ${index + 1}`}
              placeholder="Einheit"
            />
            <Input
              bind:value={item.name}
              aria-label={`Zutat, Zeile ${index + 1}`}
              placeholder="Zutat"
              suggest={api.ingredients.suggest}
              class="col-span-2 sm:col-span-1"
            />
            <Input
              bind:value={item.note}
              aria-label={`Notiz, Zeile ${index + 1}`}
              placeholder="Notiz"
              class="col-span-2 sm:col-span-1"
            />
          </div>
          <Button
            variant="ghost"
            size="icon"
            aria-label={`Zeile ${index + 1} entfernen`}
            onclick={() => remove(item.id)}
          >
            <Icon name="trash" />
          </Button>
        </Stack>
      {/if}
    {/snippet}
  </Sortable>

  <Stack direction="row" gap={2} align="center">
    <Input
      bind:value={quick}
      id="ingredient-quick"
      aria-label="Zutat eingeben"
      aria-invalid={error ? true : undefined}
      aria-describedby={error ? 'ingredient-quick-error' : undefined}
      placeholder="Zutat eingeben, z. B. „2 EL Olivenöl, kalt gepresst“"
      class="border-dashed"
      readonly={parsing}
      onkeydown={(e) => {
        if (e.key === 'Enter') {
          e.preventDefault();
          const line = quick;
          quick = '';
          queue = queue.then(() => addLines([line]));
        }
      }}
    />
  </Stack>
  {#if error}<Text id="ingredient-quick-error" variant="sm" tone="destructive">{error}</Text>{/if}
  <Text variant="sm" tone="muted">
    Menge, Einheit und Notiz werden automatisch erkannt und lassen sich korrigieren.
  </Text>

  <Stack direction="row" gap={2} wrap>
    <Button
      variant="outline"
      size="sm"
      onclick={() => (bulkOpen = !bulkOpen)}
      aria-expanded={bulkOpen}
    >
      Mehrere einfügen
    </Button>
    <Button variant="outline" size="sm" onclick={() => (rows = [...rows, groupRow()])}>
      <Icon name="plus" size="sm" />Gruppe
    </Button>
  </Stack>

  {#if bulkOpen}
    <FormField label="Eine Zutat pro Zeile" id="bulk-ingredients">
      {#snippet children(attrs)}
        <Textarea
          {...attrs}
          bind:value={bulk}
          rows={6}
          placeholder="400 g Spaghetti&#10;150 g Guanciale&#10;3 Eigelb"
        />
      {/snippet}
    </FormField>
    <Stack direction="row" gap={2}>
      <Button
        size="sm"
        disabled={parsing || !bulk.trim()}
        onclick={async () => {
          await addLines(bulk.split('\n'));
          bulk = '';
          bulkOpen = false;
        }}
      >
        {parsing ? 'Wird erkannt …' : 'Zeilen übernehmen'}
      </Button>
    </Stack>
  {/if}
</Stack>
