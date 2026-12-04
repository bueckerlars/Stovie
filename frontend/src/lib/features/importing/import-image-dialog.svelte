<script lang="ts">
  import { goto } from '$app/navigation';
  import { resolve } from '$app/paths';
  import { api, errorMessage } from '$lib/api';
  import { Alert } from '$lib/components/ui/alert';
  import { Button } from '$lib/components/ui/button';
  import { Dropzone } from '$lib/components/ui/dropzone';
  import { Form } from '$lib/components/ui/form';
  import { Icon } from '$lib/components/ui/icon';
  import { Stack } from '$lib/components/ui/stack';
  import { Text } from '$lib/components/ui/typography';
  import { ResponsiveDialog } from '$lib/components/patterns';
  import { downscale } from '$lib/utils/image-resize';
  import { handOverImport } from '../contracts';
  import { imageImportDialog } from './import-state.svelte';

  const MAX_FILES = 10;

  let files = $state<File[]>([]);
  let loading = $state(false);
  let error = $state('');

  // A reopened dialog starts empty.
  $effect(() => {
    if (imageImportDialog.open) {
      error = '';
      files = [];
    }
  });
  // The state is module wide: never carry an open dialog over to the next page.
  $effect(() => () => (imageImportDialog.open = false));

  function add(picked: File[]) {
    const all = [...files, ...picked];
    error = all.length > MAX_FILES ? `Höchstens ${MAX_FILES} Bilder pro Rezept.` : '';
    files = all.slice(0, MAX_FILES);
  }

  async function load() {
    if (!files.length) {
      error = 'Wähle zuerst ein Bild aus.';
      return;
    }
    loading = true;
    error = '';
    try {
      const images = await Promise.all(files.map((file) => downscale(file)));
      handOverImport(await api.importing.fromImages(images));
      await goto(resolve('/recipes/new'));
    } catch (e) {
      error = errorMessage(e);
    } finally {
      loading = false;
    }
  }
</script>

<ResponsiveDialog
  bind:open={imageImportDialog.open}
  title="Rezept aus Foto importieren"
  description="Die Bilder werden an den eingerichteten KI-Anbieter geschickt."
>
  <Form onsubmit={load}>
    <Stack gap={4} class="px-1 py-1">
      <Dropzone
        label="Foto aufnehmen oder Bild auswählen"
        accept="image/jpeg,image/png,image/webp"
        multiple
        disabled={loading}
        onfiles={add}
      />
      {#each files as file, i (i)}
        <Stack direction="row" gap={3} justify="between" align="center">
          <Text variant="sm">Seite {i + 1}: {file.name}</Text>
          <Button
            variant="ghost"
            size="sm"
            disabled={loading}
            aria-label={`${file.name} entfernen`}
            onclick={() => (files = files.filter((_, n) => n !== i))}
          >
            <Icon name="x" size="sm" />
          </Button>
        </Stack>
      {/each}
      {#if error}<Alert>{error}</Alert>{/if}
      <Stack direction="row" gap={3} justify="end">
        <Button type="submit" disabled={loading}>
          <Icon name="image-plus" size="sm" />{loading ? 'Wird gelesen …' : 'Laden'}
        </Button>
      </Stack>
    </Stack>
  </Form>
</ResponsiveDialog>
