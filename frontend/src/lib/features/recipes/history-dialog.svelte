<script lang="ts">
  import { api, errorMessage, type Recipe, type RecipeVersion } from '$lib/api';
  import { Alert } from '$lib/components/ui/alert';
  import { Button } from '$lib/components/ui/button';
  import { Icon } from '$lib/components/ui/icon';
  import { Stack } from '$lib/components/ui/stack';
  import { Heading, Text } from '$lib/components/ui/typography';
  import { ResponsiveDialog } from '$lib/components/patterns';
  import { formatDateTime } from '$lib/utils';
  import DiffLines from './diff-lines.svelte';
  import VersionEntry from './version-entry.svelte';
  import { diffVersions, hasChanges, type VersionDiff } from './version-diff';

  type Props = {
    open: boolean;
    recipeId: string;
    /** Changes whenever the recipe was saved, so the list reloads. */
    versionId: string;
    onrestored: (recipe: Recipe) => void;
  };

  let { open = $bindable(false), recipeId, versionId, onrestored }: Props = $props();

  let versions = $state<RecipeVersion[]>([]);
  let loaded = $state(false);
  let error = $state('');
  let selected = $state<RecipeVersion | null>(null);
  let diff = $state<VersionDiff | null>(null);
  let confirming = $state(false);
  let busy = $state(false);

  $effect(() => {
    void versionId;
    if (!open) return;
    selected = diff = null;
    confirming = false;
    error = '';
    api.recipes
      .versions(recipeId)
      .then((page) => (versions = page.items))
      .catch((e) => (error = errorMessage(e)))
      .finally(() => (loaded = true));
  });

  async function select(version: RecipeVersion) {
    const current = versions.find((v) => v.is_current);
    if (!current) return;
    selected = version;
    diff = null;
    error = '';
    try {
      const [old, now] = await Promise.all([
        api.recipes.version(recipeId, version.id),
        api.recipes.version(recipeId, current.id)
      ]);
      if (selected === version) diff = diffVersions(old, now);
    } catch (e) {
      error = errorMessage(e);
    }
  }

  async function restore() {
    if (!selected) return;
    busy = true;
    error = '';
    try {
      const recipe = await api.recipes.restore(recipeId, selected.id);
      open = false;
      onrestored(recipe);
    } catch (e) {
      error = errorMessage(e);
    } finally {
      busy = false;
    }
  }

  const back = () => {
    selected = diff = null;
    confirming = false;
    error = '';
  };
</script>

<ResponsiveDialog
  bind:open
  title="Verlauf"
  description={selected
    ? `Fassung ${selected.version_no} im Vergleich zur aktuellen Fassung.`
    : 'Jedes Speichern legt eine Fassung an. Nichts geht verloren.'}
>
  <Stack gap={4} class="max-h-[70dvh] overflow-y-auto px-1 py-1">
    {#if error}<Alert>{error}</Alert>{/if}
    {#if selected}
      <Stack direction="row" gap={2} align="center" wrap>
        <Button variant="ghost" size="sm" onclick={back}>
          <Icon name="arrow-left" size="sm" />Alle Fassungen
        </Button>
        <Text as="span" variant="sm" tone="muted">
          v{selected.version_no} · {formatDateTime(selected.created_at)}
        </Text>
      </Stack>
      {#if !diff}
        {#if !error}<Text tone="muted" role="status">Vergleich wird geladen …</Text>{/if}
      {:else}
        <Text variant="sm" tone="muted">
          <span aria-hidden="true">+</span> kommt in der aktuellen Fassung neu hinzu,
          <span aria-hidden="true">−</span> steht nur in Fassung {selected.version_no}.
        </Text>
        {#if !hasChanges(diff)}
          <Text tone="muted">Kein Unterschied zur aktuellen Fassung.</Text>
        {/if}
        {#if diff.fields.length > 0}
          <Stack as="ul" gap={2} aria-label="Geänderte Angaben">
            {#each diff.fields as field (field.label)}
              <li>
                <Text as="span" variant="label">{field.label}:</Text>
                <Text as="span" variant="sm" class="whitespace-pre-line">
                  <span class="text-destructive">{field.before || '(leer)'}</span>
                  <span aria-label="wurde zu">→</span>
                  <span class="text-herb-soft-foreground">{field.after || '(leer)'}</span>
                </Text>
              </li>
            {/each}
          </Stack>
        {/if}
        {#if diff.ingredients.some((l) => l.kind !== 'same')}
          <Stack gap={2}>
            <Heading variant="h3" level={3}>Zutaten</Heading>
            <DiffLines lines={diff.ingredients} label="Zutaten im Vergleich" />
          </Stack>
        {/if}
        {#if diff.steps.some((l) => l.kind !== 'same')}
          <Stack gap={2}>
            <Heading variant="h3" level={3}>Zubereitung</Heading>
            <DiffLines lines={diff.steps} label="Zubereitung im Vergleich" />
          </Stack>
        {/if}
        {#if confirming}
          <Alert tone="butter">
            Daraus wird eine neue Fassung. Die aktuelle bleibt im Verlauf erhalten.
          </Alert>
          <Stack direction="row" gap={2} wrap>
            <Button disabled={busy} onclick={restore}>Jetzt wiederherstellen</Button>
            <Button variant="secondary" onclick={() => (confirming = false)}>Abbrechen</Button>
          </Stack>
        {:else}
          <Button variant="outline" class="w-fit" onclick={() => (confirming = true)}>
            <Icon name="rotate-ccw" size="sm" />Diese Fassung wiederherstellen
          </Button>
        {/if}
      {/if}
    {:else if !loaded}
      <Text tone="muted" role="status">Verlauf wird geladen …</Text>
    {:else}
      <Stack as="ul" gap={0} aria-label="Fassungen">
        {#each versions as version (version.id)}
          <VersionEntry {version} onselect={select} />
        {/each}
      </Stack>
    {/if}
  </Stack>
</ResponsiveDialog>
