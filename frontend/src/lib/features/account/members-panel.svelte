<script lang="ts">
  import { onMount } from 'svelte';
  import { api, errorMessage, type AiLimits, type User } from '$lib/api';
  import { Alert } from '$lib/components/ui/alert';
  import { Button } from '$lib/components/ui/button';
  import { Stack } from '$lib/components/ui/stack';
  import { Text } from '$lib/components/ui/typography';
  import { SettingsSection } from '$lib/components/patterns';
  import { capabilities } from '../capabilities.svelte';
  import { session } from '../session.svelte';
  import AiLimitDialog from './ai-limit-dialog.svelte';
  import MemberRow from './member-row.svelte';

  let users = $state<User[]>([]);
  let error = $state('');
  let ai = $state<AiLimits | null>(null);
  let defaultOpen = $state(false);

  onMount(async () => {
    try {
      users = (await api.admin.users()).items;
      if (capabilities.current['ai.import_text']) await loadAi();
    } catch (e) {
      error = errorMessage(e);
    }
  });

  async function loadAi() {
    ai = await api.admin.aiLimits();
  }

  const defaultLabel = (limit: number | null) =>
    limit === null
      ? 'unbegrenzt'
      : limit === 0
        ? 'gesperrt'
        : `${limit} ${limit === 1 ? 'Anfrage' : 'Anfragen'} pro Monat`;

  async function saveDefault(limit: number | null | undefined) {
    await api.admin.setDefaultAiLimit(limit ?? null);
    await loadAi();
  }

  /** Someone without an entry has neither an own limit nor a use this month. */
  const usage = (id: string) =>
    ai &&
    (ai.users.find((u) => u.user_id === id) ?? {
      user_id: id,
      used: 0,
      limit: ai.default_limit,
      has_own_limit: false
    });

  function replace(updated: User) {
    users = users.map((u) => (u.id === updated.id ? updated : u));
    if (updated.id === session.user?.id) session.user = updated;
  }
</script>

<SettingsSection>
  {#if error}<Alert>{error}</Alert>{/if}
  {#if ai}
    <Stack direction="row" gap={3} align="center" justify="between" wrap class="pb-3">
      <Text variant="sm" tone="muted">KI-Standardlimit: {defaultLabel(ai.default_limit)}</Text>
      <Button variant="outline" size="sm" onclick={() => (defaultOpen = true)}>
        Standardlimit ändern
      </Button>
    </Stack>
    {#if defaultOpen}
      <AiLimitDialog
        bind:open={defaultOpen}
        title="KI-Standardlimit"
        description="Gilt für alle ohne eigenes Limit."
        value={ai.default_limit}
        save={saveDefault}
      />
    {/if}
  {/if}
  <Stack as="ul" gap={0}>
    {#each users as user (user.id)}
      <MemberRow
        {user}
        isSelf={user.id === session.user?.id}
        onchange={replace}
        ai={usage(user.id)}
        onaichange={loadAi}
      />
    {/each}
  </Stack>
</SettingsSection>
