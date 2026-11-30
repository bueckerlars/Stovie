<script lang="ts">
  import { onMount } from 'svelte';
  import { api, errorMessage, type Recipe, type RecipeVersion } from '$lib/api';
  import { Alert } from '$lib/components/ui/alert';
  import { Stack } from '$lib/components/ui/stack';
  import { ConfirmDialog, SettingsSection } from '$lib/components/patterns';
  import VersionEntry from './version-entry.svelte';

  type Props = {
    recipeId: string;
    /** Changes whenever the recipe was saved, so the list reloads. */
    versionId: string;
    onrestored: (recipe: Recipe) => void;
  };

  let { recipeId, versionId, onrestored }: Props = $props();

  let versions = $state<RecipeVersion[]>([]);
  let error = $state('');
  let busy = $state(false);
  let pending = $state<RecipeVersion | null>(null);
  let confirmOpen = $state(false);

  async function load() {
    try {
      versions = (await api.recipes.versions(recipeId)).items;
    } catch (e) {
      error = errorMessage(e);
    }
  }

  onMount(load);
  $effect(() => {
    void versionId;
    load();
  });

  async function restore() {
    if (!pending) return;
    busy = true;
    error = '';
    try {
      onrestored(await api.recipes.restore(recipeId, pending.id));
    } catch (e) {
      error = errorMessage(e);
    } finally {
      busy = false;
    }
  }
</script>

<SettingsSection
  title="Frühere Fassungen"
  description="Jedes Speichern legt eine Fassung an. Nichts geht verloren."
>
  <Stack gap={3}>
    {#if error}<Alert>{error}</Alert>{/if}
    <Stack as="ul" gap={0}>
      {#each versions as version (version.id)}
        <VersionEntry
          {version}
          {busy}
          currentTitle={versions.find((v) => v.is_current)?.title}
          onrestore={(v) => {
            pending = v;
            confirmOpen = true;
          }}
        />
      {/each}
    </Stack>
  </Stack>
</SettingsSection>

<ConfirmDialog
  bind:open={confirmOpen}
  title={`Fassung ${pending?.version_no ?? ''} wiederherstellen?`}
  description="Daraus wird eine neue Fassung. Die aktuelle bleibt in der Liste erhalten."
  confirmLabel="Wiederherstellen"
  onconfirm={restore}
/>
