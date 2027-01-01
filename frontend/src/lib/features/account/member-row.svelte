<script lang="ts">
  import {
    api,
    errorMessage,
    type AiUserUsage,
    type ResetLink,
    type Role,
    type User
  } from '$lib/api';
  import { Alert } from '$lib/components/ui/alert';
  import { Avatar } from '$lib/components/ui/avatar';
  import { Badge } from '$lib/components/ui/badge';
  import { Button } from '$lib/components/ui/button';
  import { Card } from '$lib/components/ui/card';
  import { Icon } from '$lib/components/ui/icon';
  import { Select } from '$lib/components/ui/select';
  import { Stack } from '$lib/components/ui/stack';
  import { Switch } from '$lib/components/ui/switch';
  import { Text } from '$lib/components/ui/typography';
  import { CopyField } from '$lib/components/patterns';
  import { aiUsageLabel, relativeTime } from '$lib/utils';
  import { capabilities } from '../capabilities.svelte';
  import { session } from '../session.svelte';
  import AiLimitDialog from './ai-limit-dialog.svelte';
  import McpCeilingDialog from './mcp-ceiling-dialog.svelte';

  type Props = {
    user: User;
    isSelf: boolean;
    onchange: (user: User) => void;
    /** `null`: no model is configured. */
    ai: AiUserUsage | null;
    onaichange: () => Promise<void>;
  };

  let { user, isSelf, onchange, ai, onaichange }: Props = $props();

  let aiOpen = $state(false);

  async function saveAi(limit: number | null | undefined) {
    if (limit === undefined) await api.admin.resetAiLimit(user.id);
    else await api.admin.setAiLimit(user.id, limit);
    await onaichange();
  }

  let error = $state('');
  let resetLink = $state<ResetLink | null>(null);
  let mcpOpen = $state(false);

  async function patch(change: { role?: Role; is_active?: boolean }) {
    error = '';
    try {
      onchange(await api.admin.updateUser(user.id, change));
    } catch (e) {
      error = errorMessage(e);
    }
  }

  async function createResetLink() {
    error = '';
    try {
      resetLink = await api.admin.resetLink(user.id);
    } catch (e) {
      error = errorMessage(e);
    }
  }
</script>

<Stack as="li" gap={3} class="border-t border-muted py-3 first:border-t-0">
  <Stack direction="row" gap={3} align="center" wrap>
    <Avatar name={user.display_name} />
    <Stack gap={0} class="min-w-40 flex-1">
      <Text variant="label" class="truncate">
        {user.display_name}{#if isSelf}<Badge class="ml-2">Du</Badge>{/if}
      </Text>
      <Text variant="sm" tone="muted" class="truncate">{user.email}</Text>
    </Stack>
    <Select
      aria-label={`Rolle von ${user.display_name}`}
      value={user.role}
      class="w-36"
      onchange={(event) => patch({ role: event.currentTarget.value as Role })}
    >
      <option value="admin">Admin</option>
      <option value="member">Mitglied</option>
    </Select>
    <Stack direction="row" gap={2} align="center" class="w-28">
      <Switch
        aria-label={`${user.display_name} ist aktiv`}
        checked={user.is_active}
        onCheckedChange={(checked) => patch({ is_active: checked })}
      />
      <Text variant="sm" tone="muted">{user.is_active ? 'Aktiv' : 'Gesperrt'}</Text>
    </Stack>
    <Text variant="sm" tone="muted" class="w-28">
      {user.last_login_at ? relativeTime(user.last_login_at) : 'noch nie angemeldet'}
    </Text>
    {#if capabilities.current['mcp.server']}
      <Button
        variant="outline"
        size="sm"
        aria-label={`MCP-Rechte von ${user.display_name}`}
        onclick={() => (mcpOpen = true)}
      >
        MCP
      </Button>
    {/if}
    {#if ai}
      <Button
        variant="outline"
        size="sm"
        aria-label={`KI-Limit von ${user.display_name}: ${aiUsageLabel(ai.used, ai.limit)}`}
        onclick={() => (aiOpen = true)}
      >
        KI: {aiUsageLabel(ai.used, ai.limit)}
      </Button>
    {/if}
    <Button variant="outline" size="sm" onclick={createResetLink}>
      <Icon name="key-round" size="sm" />Reset-Link
    </Button>
  </Stack>
  {#if error}<Alert>{error}</Alert>{/if}
  {#if mcpOpen}<McpCeilingDialog {user} bind:open={mcpOpen} />{/if}
  {#if ai && aiOpen}
    <AiLimitDialog
      bind:open={aiOpen}
      title={`KI-Limit von ${user.display_name}`}
      description={`Diesen Monat genutzt: ${ai.used}.`}
      value={ai.has_own_limit ? ai.limit : undefined}
      withDefault
      save={saveAi}
    />
  {/if}
  {#if resetLink}
    <Card tone="butter" class="p-3">
      <Stack gap={2}>
        <Text variant="sm">
          Reset-Link für {user.display_name}, läuft {relativeTime(resetLink.expires_at)} ab. Er wird nur
          jetzt angezeigt.{session.passkeys
            ? ' Wer ihn einlöst, verliert auch alle Passkeys des Kontos.'
            : ''}
        </Text>
        <CopyField
          label={`Reset-Link für ${user.display_name}`}
          value={resetLink.link}
          shareTitle="Passwort zurücksetzen"
        />
      </Stack>
    </Card>
  {/if}
</Stack>
