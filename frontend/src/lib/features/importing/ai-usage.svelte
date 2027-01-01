<script lang="ts">
  import { onMount } from 'svelte';
  import { api, errorMessage, type AiUsage } from '$lib/api';
  import { Alert } from '$lib/components/ui/alert';
  import { Text } from '$lib/components/ui/typography';
  import { SettingsSection } from '$lib/components/patterns';
  import { aiUsageLabel } from '$lib/utils';

  let usage = $state<AiUsage | null>(null);
  let error = $state('');

  onMount(async () => {
    try {
      usage = await api.importing.aiUsage();
    } catch (e) {
      error = errorMessage(e);
    }
  });

  // The server counts months in UTC.
  const resets = (at: string) =>
    new Date(at).toLocaleDateString('de-DE', { day: 'numeric', month: 'long', timeZone: 'UTC' });
</script>

<SettingsSection description="Importe und Rezeptideen, für die ein KI-Modell arbeitet.">
  {#if error}<Alert>{error}</Alert>{/if}
  {#if usage?.limit === 0}
    <Text>Die KI-Funktionen sind für dein Konto gesperrt.</Text>
  {:else if usage}
    <Text variant="label">Diesen Monat: {aiUsageLabel(usage.used, usage.limit)}</Text>
    {#if usage.limit !== null}
      <Text variant="sm" tone="muted">Neu ab {resets(usage.resets_at)}.</Text>
    {/if}
  {/if}
</SettingsSection>
