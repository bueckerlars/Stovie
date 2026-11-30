<script lang="ts">
  import { onMount } from 'svelte';
  import { api, errorMessage, type DeviceSession } from '$lib/api';
  import { Alert } from '$lib/components/ui/alert';
  import { Badge } from '$lib/components/ui/badge';
  import { Button } from '$lib/components/ui/button';
  import { Stack } from '$lib/components/ui/stack';
  import { Text } from '$lib/components/ui/typography';
  import { ConfirmDialog, SettingsSection } from '$lib/components/patterns';
  import { describeUserAgent, relativeTime } from '$lib/utils';
  import { logout } from '../session.svelte';

  let sessions = $state<DeviceSession[]>([]);
  let error = $state('');
  let confirmAll = $state(false);

  onMount(async () => {
    try {
      sessions = await api.me.sessions();
    } catch (e) {
      error = errorMessage(e);
    }
  });

  async function revoke(id: string) {
    error = '';
    try {
      await api.me.revokeSession(id);
      sessions = sessions.filter((s) => s.id !== id);
    } catch (e) {
      error = errorMessage(e);
    }
  }
</script>

<SettingsSection
  title="Aktive Sitzungen"
  description="Geräte, auf denen du angemeldet bist. Kennst du eins nicht, melde es ab."
>
  {#snippet actions()}
    <Button variant="outline" size="sm" onclick={() => (confirmAll = true)}>
      Überall abmelden
    </Button>
  {/snippet}
  {#if error}<Alert class="mb-3">{error}</Alert>{/if}
  <Stack gap={0} as="ul">
    {#each sessions as s (s.id)}
      <Stack
        as="li"
        direction="row"
        gap={3}
        align="center"
        justify="between"
        wrap
        class="border-t border-muted py-3 first:border-t-0"
      >
        <Stack gap={0}>
          <Text variant="label">{describeUserAgent(s.user_agent)}</Text>
          <Text variant="sm" tone="muted">{s.ip} · zuletzt {relativeTime(s.last_used_at)}</Text>
        </Stack>
        {#if s.current}
          <Badge variant="herb">Dieses Gerät</Badge>
        {:else}
          <Button
            variant="outline"
            size="sm"
            aria-label={`Sitzung auf ${describeUserAgent(s.user_agent)} abmelden`}
            onclick={() => revoke(s.id)}
          >
            Abmelden
          </Button>
        {/if}
      </Stack>
    {/each}
  </Stack>
</SettingsSection>

<ConfirmDialog
  bind:open={confirmAll}
  title="Überall abmelden?"
  description="Du wirst auf allen Geräten abgemeldet, auch auf diesem."
  confirmLabel="Überall abmelden"
  destructive
  onconfirm={() => logout(true)}
/>
