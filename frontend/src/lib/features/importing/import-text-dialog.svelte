<script lang="ts">
  import { errorMessage } from '$lib/api';
  import { Alert } from '$lib/components/ui/alert';
  import { Button } from '$lib/components/ui/button';
  import { Form } from '$lib/components/ui/form';
  import { Icon } from '$lib/components/ui/icon';
  import { Stack } from '$lib/components/ui/stack';
  import { Textarea } from '$lib/components/ui/textarea';
  import { FormField, ResponsiveDialog } from '$lib/components/patterns';
  import { textImportDialog } from './import-state.svelte';
  import { startImport } from './start-import';

  let text = $state('');
  let loading = $state(false);
  let error = $state('');

  // A reopened dialog starts without the last error.
  $effect(() => {
    if (textImportDialog.open) error = '';
  });
  // The state is module wide: never carry an open dialog over to the next page.
  $effect(() => () => (textImportDialog.open = false));

  async function load() {
    const source = text.trim();
    if (!source) {
      error = 'Füge zuerst einen Text ein.';
      return;
    }
    loading = true;
    error = '';
    try {
      await startImport({ text: source });
      textImportDialog.open = false;
    } catch (e) {
      error = errorMessage(e);
    } finally {
      loading = false;
    }
  }
</script>

<ResponsiveDialog
  bind:open={textImportDialog.open}
  title="Rezept aus Text importieren"
  description="Der Text wird an den eingerichteten KI-Anbieter geschickt."
>
  <Form onsubmit={load}>
    <Stack gap={4} class="px-1 py-1">
      <FormField label="Rezepttext" id="import-text">
        {#snippet children(attrs)}
          <Textarea {...attrs} bind:value={text} rows={8} maxlength={20000} />
        {/snippet}
      </FormField>
      {#if error}<Alert>{error}</Alert>{/if}
      <Stack direction="row" gap={3} justify="end">
        <Button type="submit" disabled={loading}>
          <Icon name="file-text" size="sm" />{loading ? 'Wird gesendet …' : 'Laden'}
        </Button>
      </Stack>
    </Stack>
  </Form>
</ResponsiveDialog>
