<script lang="ts">
  import { onMount } from 'svelte';
  import { api, errorMessage, type AuditEntry } from '$lib/api';
  import { Alert } from '$lib/components/ui/alert';
  import { Button } from '$lib/components/ui/button';
  import { Stack } from '$lib/components/ui/stack';
  import { Text } from '$lib/components/ui/typography';
  import { SettingsSection } from '$lib/components/patterns';
  import { formatDateTime } from '$lib/utils';

  const LABELS: Record<string, string> = {
    login: 'Angemeldet',
    login_failed: 'Anmeldung fehlgeschlagen',
    password_change: 'Passwort geändert',
    password_reset: 'Passwort zurückgesetzt',
    passkey_added: 'Passkey hinzugefügt',
    passkey_removed: 'Passkey entfernt',
    invite_created: 'Einladung erstellt',
    invite_used: 'Einladung eingelöst',
    settings_changed: 'Einstellung geändert',
    user_deactivated: 'Konto gesperrt',
    api_token_created: 'MCP-Token erstellt',
    api_token_changed: 'MCP-Token geändert',
    api_token_revoked: 'MCP-Token widerrufen',
    mcp_ceiling_changed: 'MCP-Obergrenze geändert',
    mcp_write: 'Änderung über MCP'
  };

  let entries = $state<AuditEntry[]>([]);
  let next = $state<string | null>(null);
  let error = $state('');

  async function load(cursor?: string) {
    try {
      const page = await api.admin.audit(cursor);
      entries = [...entries, ...page.items];
      next = page.next_cursor;
    } catch (e) {
      error = errorMessage(e);
    }
  }
  onMount(() => load());
</script>

<SettingsSection title="Protokoll" description="Anmeldungen und Änderungen im Haushalt.">
  {#if error}<Alert>{error}</Alert>{/if}
  <Stack as="ul" gap={0}>
    {#each entries as entry (entry.id)}
      <Stack as="li" gap={0} class="border-t border-muted py-3 first:border-t-0">
        <Text variant="label">{LABELS[entry.type] ?? entry.type}</Text>
        <Text variant="sm" tone="muted">
          {formatDateTime(entry.created_at)} · {entry.ip}{Object.keys(entry.details).length
            ? ` · ${Object.entries(entry.details)
                .map(([k, v]) => `${k}: ${v}`)
                .join(', ')}`
            : ''}
        </Text>
      </Stack>
    {/each}
  </Stack>
  {#if next}
    <Button variant="outline" size="sm" class="mt-3" onclick={() => load(next ?? undefined)}>
      Mehr laden
    </Button>
  {/if}
</SettingsSection>
