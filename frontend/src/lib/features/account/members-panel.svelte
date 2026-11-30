<script lang="ts">
  import { onMount } from 'svelte';
  import { api, errorMessage, type User } from '$lib/api';
  import { Alert } from '$lib/components/ui/alert';
  import { Stack } from '$lib/components/ui/stack';
  import { SettingsSection } from '$lib/components/patterns';
  import { session } from '../session.svelte';
  import MemberRow from './member-row.svelte';

  let users = $state<User[]>([]);
  let error = $state('');

  onMount(async () => {
    try {
      users = (await api.admin.users()).items;
    } catch (e) {
      error = errorMessage(e);
    }
  });

  function replace(updated: User) {
    users = users.map((u) => (u.id === updated.id ? updated : u));
    if (updated.id === session.user?.id) session.user = updated;
  }
</script>

<SettingsSection title="Mitglieder">
  {#if error}<Alert>{error}</Alert>{/if}
  <Stack as="ul" gap={0}>
    {#each users as user (user.id)}
      <MemberRow {user} isSelf={user.id === session.user?.id} onchange={replace} />
    {/each}
  </Stack>
</SettingsSection>
