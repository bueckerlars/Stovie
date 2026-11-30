<script lang="ts">
  import { api, errorMessage, type ResetLink, type Role, type User } from '$lib/api';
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
  import { relativeTime } from '$lib/utils';

  type Props = { user: User; isSelf: boolean; onchange: (user: User) => void };

  let { user, isSelf, onchange }: Props = $props();

  let error = $state('');
  let resetLink = $state<ResetLink | null>(null);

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
      class="h-10 w-36"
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
    <Button variant="outline" size="sm" onclick={createResetLink}>
      <Icon name="key-round" size="sm" />Reset-Link
    </Button>
  </Stack>
  {#if error}<Alert>{error}</Alert>{/if}
  {#if resetLink}
    <Card tone="butter" class="p-3">
      <Stack gap={2}>
        <Text variant="sm">
          Reset-Link für {user.display_name}, läuft {relativeTime(resetLink.expires_at)} ab. Er wird nur
          jetzt angezeigt.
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
