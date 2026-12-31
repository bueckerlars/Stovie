<script lang="ts">
  import { untrack } from 'svelte';
  import { errorMessage } from '$lib/api';
  import { Alert } from '$lib/components/ui/alert';
  import { Button } from '$lib/components/ui/button';
  import { Dropzone } from '$lib/components/ui/dropzone';
  import { Form } from '$lib/components/ui/form';
  import { Icon } from '$lib/components/ui/icon';
  import { Stack } from '$lib/components/ui/stack';
  import { Text } from '$lib/components/ui/typography';
  import { ResponsiveDialog } from '$lib/components/patterns';
  import { pdfImportDialog } from './import-state.svelte';
  import { startImport } from './start-import';

  let file = $state<File | null>(null);
  let loading = $state(false);
  let error = $state('');

  // A reopened dialog starts empty.
  $effect(() => {
    if (pdfImportDialog.open) {
      error = '';
      file = null;
    }
  });
  // A dropped file opens the dialog, or replaces the one in the open dialog.
  $effect(() => {
    const dropped = pdfImportDialog.files[0];
    if (!pdfImportDialog.open || !dropped) return;
    untrack(() => {
      pdfImportDialog.files = [];
      if (loading) return; // another file is being sent
      error = '';
      file = dropped;
    });
  });
  // The state is module wide: never carry an open dialog over to the next page.
  $effect(() => () => (pdfImportDialog.open = false));

  async function load() {
    if (!file) {
      error = 'Wähle zuerst ein PDF aus.';
      return;
    }
    loading = true;
    error = '';
    try {
      await startImport({ files: [file] });
      pdfImportDialog.open = false;
    } catch (e) {
      error = errorMessage(e);
    } finally {
      loading = false;
    }
  }
</script>

<ResponsiveDialog
  bind:open={pdfImportDialog.open}
  title="Rezept aus PDF importieren"
  description="Bis zu 10 Seiten. Text und Seiten werden an den eingerichteten KI-Anbieter geschickt."
>
  <Form onsubmit={load}>
    <Stack gap={4} class="px-1 py-1">
      <Dropzone
        label="PDF auswählen"
        accept="application/pdf"
        disabled={loading}
        onfiles={(picked) => ((file = picked[0]), (error = ''))}
      />
      {#if file}<Text variant="sm">{file.name}</Text>{/if}
      {#if error}<Alert>{error}</Alert>{/if}
      <Stack direction="row" gap={3} justify="end">
        <Button type="submit" disabled={loading}>
          <Icon name="file-text" size="sm" />{loading ? 'Wird gesendet …' : 'Laden'}
        </Button>
      </Stack>
    </Stack>
  </Form>
</ResponsiveDialog>
