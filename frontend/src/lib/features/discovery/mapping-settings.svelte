<script lang="ts">
  import { api, errorMessage, type IngredientMapping } from '$lib/api';
  import { Alert } from '$lib/components/ui/alert';
  import { Button } from '$lib/components/ui/button';
  import { Form } from '$lib/components/ui/form';
  import { Input } from '$lib/components/ui/input';
  import { Select } from '$lib/components/ui/select';
  import { Stack } from '$lib/components/ui/stack';
  import { Text } from '$lib/components/ui/typography';
  import { SettingsSection } from '$lib/components/patterns';

  const SOURCES = { catalog: 'Katalog', model: 'KI', user: 'Eigene' };

  let mappings = $state<IngredientMapping[] | null>(null);
  let q = $state('');
  let only = $state<'all' | 'unmapped' | 'model' | 'user'>('all');
  /** Name of the row being changed. */
  let editing = $state<string | null>(null);
  let wanted = $state('');
  let error = $state('');
  let saving = $state(false);

  $effect(() => {
    api.discovery.mappings().then(
      (found) => (mappings = found),
      (e) => (error = errorMessage(e))
    );
  });

  const shown = $derived.by(() => {
    const typed = q.trim().toLowerCase();
    return (mappings ?? []).filter(
      (m) =>
        (only === 'all' || (only === 'unmapped' ? !m.catalog_name : m.source === only)) &&
        `${m.name} ${m.catalog_name ?? ''}`.toLowerCase().includes(typed)
    );
  });

  function edit(mapping: IngredientMapping) {
    editing = mapping.name;
    wanted = mapping.catalog_name ?? '';
    error = '';
  }

  async function save(name: string, catalogName: string | null) {
    saving = true;
    error = '';
    try {
      const changed = await api.discovery.correct(name, catalogName);
      mappings = (mappings ?? []).map((m) => (m.name === name ? changed : m));
      editing = null;
    } catch (e) {
      error = errorMessage(e);
    } finally {
      saving = false;
    }
  }
</script>

<SettingsSection
  title="Zutaten-Zuordnung"
  description="Welche Zutat hinter den Namen in deinen Rezepten steckt. „Was kann ich kochen?“ sucht danach. Der Text in den Rezepten bleibt, wie er ist."
>
  <Stack gap={4}>
    {#if error && !editing}<Alert>{error}</Alert>{/if}
    {#if mappings?.length === 0}
      <Text variant="sm" tone="muted">Deine Rezepte haben noch keine Zutaten.</Text>
    {:else if mappings}
      <Stack direction="row" gap={3} wrap>
        <Input
          type="search"
          aria-label="Zutat suchen"
          placeholder="Zutat suchen"
          class="w-56"
          bind:value={q}
        />
        <Select aria-label="Zuordnungen anzeigen" class="w-48" bind:value={only}>
          <option value="all">Alle</option>
          <option value="unmapped">Ohne Zuordnung</option>
          <option value="model">Von der KI</option>
          <option value="user">Eigene</option>
        </Select>
      </Stack>
      {#if shown.length === 0}
        <Text variant="sm" tone="muted">Keine Zutat gefunden.</Text>
      {/if}
      <ul class="max-h-96 divide-y divide-border overflow-y-auto" aria-label="Zuordnungen">
        {#each shown as mapping (mapping.name)}
          <li class="py-3 pr-2">
            {#if editing === mapping.name}
              <Form
                onsubmit={() => {
                  if (wanted.trim()) void save(mapping.name, wanted.trim());
                }}
              >
                <Stack gap={3}>
                  <Text variant="label">{mapping.name}</Text>
                  <Input
                    aria-label={`Katalogeintrag für ${mapping.name}`}
                    placeholder="Zutat aus dem Katalog"
                    suggest={api.ingredients.suggest}
                    bind:value={wanted}
                  />
                  {#if error}<Alert>{error}</Alert>{/if}
                  <Stack direction="row" gap={2} wrap>
                    <Button type="submit" size="sm" disabled={saving || !wanted.trim()}>
                      Speichern
                    </Button>
                    <Button
                      variant="outline"
                      size="sm"
                      disabled={saving}
                      onclick={() => save(mapping.name, null)}
                    >
                      Keine Zuordnung
                    </Button>
                    <Button
                      variant="ghost"
                      size="sm"
                      onclick={() => {
                        editing = null;
                        error = '';
                      }}
                    >
                      Abbrechen
                    </Button>
                  </Stack>
                </Stack>
              </Form>
            {:else}
              <Stack direction="row" gap={3} align="center" justify="between">
                <Stack gap={1} class="min-w-0">
                  <Text>{mapping.name}</Text>
                  <Text variant="sm" tone="muted">
                    {mapping.catalog_name ?? 'Keine Zuordnung'}{mapping.source
                      ? ` · ${SOURCES[mapping.source]}`
                      : ''} · {mapping.count === 1 ? '1-mal' : `${mapping.count}-mal`} verwendet
                  </Text>
                </Stack>
                <Button
                  variant="ghost"
                  size="sm"
                  aria-label={`Zuordnung für ${mapping.name} ändern`}
                  onclick={() => edit(mapping)}
                >
                  Ändern
                </Button>
              </Stack>
            {/if}
          </li>
        {/each}
      </ul>
    {/if}
  </Stack>
</SettingsSection>
