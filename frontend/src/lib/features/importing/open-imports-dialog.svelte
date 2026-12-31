<script lang="ts">
  import { api, errorMessage, type ImportJob } from '$lib/api';
  import { Alert } from '$lib/components/ui/alert';
  import { Button } from '$lib/components/ui/button';
  import { Stack } from '$lib/components/ui/stack';
  import { Text } from '$lib/components/ui/typography';
  import { ResponsiveDialog } from '$lib/components/patterns';
  import { relativeTime } from '$lib/utils/time';
  import { openImportsDialog } from './import-state.svelte';
  import { jobLabel, newRecipeHref, statusLabel } from './labels';

  let jobs = $state<ImportJob[] | null>(null);
  let error = $state('');
  let busy = $state(false);

  async function load() {
    error = '';
    try {
      jobs = await api.importing.openJobs();
    } catch (e) {
      error = errorMessage(e);
    }
  }

  $effect(() => {
    if (openImportsDialog.open) void load();
  });
  // The state is module wide: never carry an open dialog over to the next page.
  $effect(() => () => (openImportsDialog.open = false));

  async function act(call: () => Promise<unknown>) {
    busy = true;
    try {
      await call();
      await load();
    } catch (e) {
      error = errorMessage(e);
    } finally {
      busy = false;
    }
  }
</script>

<ResponsiveDialog
  bind:open={openImportsDialog.open}
  title="Offene Importe"
  description="Importe, die noch nicht als Rezept gespeichert sind. Sie behalten ihr Original, bis du sie verwirfst."
>
  <Stack gap={4} class="px-1 py-1">
    {#if error}<Alert>{error}</Alert>{/if}
    {#if jobs && !jobs.length}
      <Text tone="muted">Keine offenen Importe.</Text>
    {/if}
    {#each jobs ?? [] as job (job.id)}
      <Stack gap={2}>
        <Stack direction="row" gap={3} justify="between" align="center">
          <Stack gap={0}>
            <Text class="font-semibold">{jobLabel(job)}</Text>
            <Text variant="sm" tone="muted">
              {statusLabel(job)} · {relativeTime(job.created_at)}
            </Text>
          </Stack>
          <Stack direction="row" gap={2}>
            {#if job.status === 'failed'}
              <Button
                size="sm"
                variant="secondary"
                disabled={busy}
                onclick={() => act(() => api.importing.retry(job.id))}
              >
                Erneut versuchen
              </Button>
            {:else}
              <Button
                size="sm"
                variant="secondary"
                href={newRecipeHref(job.id)}
                onclick={() => (openImportsDialog.open = false)}
              >
                Öffnen
              </Button>
            {/if}
            {#if job.status !== 'extracting'}
              <Button
                size="sm"
                variant="ghost"
                disabled={busy}
                onclick={() => act(() => api.importing.discard(job.id))}
              >
                Verwerfen
              </Button>
            {/if}
          </Stack>
        </Stack>
        {#if job.error}<Text variant="sm" tone="muted">{job.error.detail}</Text>{/if}
      </Stack>
    {/each}
  </Stack>
</ResponsiveDialog>
