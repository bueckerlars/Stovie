<script lang="ts">
  import { errorMessage } from '$lib/api';
  import { Alert } from '$lib/components/ui/alert';
  import { Button } from '$lib/components/ui/button';
  import { Form } from '$lib/components/ui/form';
  import { Icon } from '$lib/components/ui/icon';
  import { Input } from '$lib/components/ui/input';
  import { Stack } from '$lib/components/ui/stack';
  import { Text } from '$lib/components/ui/typography';
  import { FormField, ResponsiveDialog } from '$lib/components/patterns';
  import { capabilities } from '../capabilities.svelte';
  import { importDialog } from './import-state.svelte';
  import { startImport } from './start-import';

  let url = $state('');
  let loading = $state(false);
  let error = $state('');

  // A reopened dialog starts without the last error.
  $effect(() => {
    if (importDialog.open) error = '';
  });
  // The state is module wide: never carry an open dialog over to the next page.
  $effect(() => () => (importDialog.open = false));

  async function load() {
    const target = url.trim();
    if (!target) {
      error = 'Füge zuerst einen Link ein.';
      return;
    }
    loading = true;
    error = '';
    try {
      await startImport({ url: target });
      importDialog.open = false;
    } catch (e) {
      error = errorMessage(e);
    } finally {
      loading = false;
    }
  }
</script>

<ResponsiveDialog
  bind:open={importDialog.open}
  title="Rezept von Link importieren"
  description="Funktioniert bei Seiten, die ihr Rezept strukturiert auszeichnen (die meisten großen Rezeptseiten)."
>
  <Form onsubmit={load}>
    <Stack gap={4} class="px-1 py-1">
      <FormField label="Rezept-URL" id="import-url">
        {#snippet children(attrs)}
          <Input {...attrs} bind:value={url} type="url" inputmode="url" placeholder="https://" />
        {/snippet}
      </FormField>
      {#if error}<Alert>{error}</Alert>{/if}
      <Stack direction="row" gap={3} justify="end">
        <Button type="submit" disabled={loading}>
          <Icon name="link" size="sm" />{loading ? 'Wird gesendet …' : 'Laden'}
        </Button>
      </Stack>
      <Text variant="sm" tone="muted">Sonst lege das Rezept von Hand an.</Text>
      {#if capabilities.current['ai.import_text']}
        <Text variant="sm" tone="muted">
          Erkennt Stovie auf der Seite kein Rezept, wird ihr Text an den eingerichteten KI-Anbieter
          geschickt.
        </Text>
      {/if}
    </Stack>
  </Form>
</ResponsiveDialog>
