<script lang="ts">
  import { onMount } from 'svelte';
  import { api, errorMessage, type AiLimits, type AiUsage, type User } from '$lib/api';
  import { Alert } from '$lib/components/ui/alert';
  import { Button } from '$lib/components/ui/button';
  import { Stack } from '$lib/components/ui/stack';
  import { Text } from '$lib/components/ui/typography';
  import { SettingsSection } from '$lib/components/patterns';
  import { aiUsageLabel } from '$lib/utils';
  import { session } from '../session.svelte';
  import AiLimitDialog from './ai-limit-dialog.svelte';

  const isAdmin = $derived(session.user?.role === 'admin');

  let usage = $state<AiUsage | null>(null);
  let limits = $state<AiLimits | null>(null);
  let users = $state<User[]>([]);
  let error = $state('');
  /** Whose limit the dialog changes; `'default'`: everyone's without an own one. */
  let editing = $state<User | 'default' | null>(null);
  let open = $state(false);

  onMount(async () => {
    try {
      if (isAdmin) users = (await api.admin.users()).items;
      await load();
    } catch (e) {
      error = errorMessage(e);
    }
  });

  async function load() {
    usage = await api.importing.aiUsage();
    if (isAdmin) limits = await api.admin.aiLimits();
  }

  /** Someone without an entry has neither an own limit nor a use this month. */
  const of = (id: string) =>
    limits?.users.find((u) => u.user_id === id) ?? {
      used: 0,
      limit: limits?.default_limit ?? null,
      has_own_limit: false
    };

  const defaultLabel = (limit: number | null) =>
    limit === null
      ? 'unbegrenzt'
      : limit === 0
        ? 'gesperrt'
        : `${limit} ${limit === 1 ? 'Anfrage' : 'Anfragen'} pro Monat`;

  function edit(target: User | 'default') {
    editing = target;
    open = true;
  }

  async function save(limit: number | null | undefined) {
    if (editing === 'default') await api.admin.setDefaultAiLimit(limit ?? null);
    else if (editing && limit === undefined) await api.admin.resetAiLimit(editing.id);
    else if (editing) await api.admin.setAiLimit(editing.id, limit ?? null);
    await load();
  }

  // The server counts months in UTC.
  const resets = (at: string) =>
    new Date(at).toLocaleDateString('de-DE', { day: 'numeric', month: 'long', timeZone: 'UTC' });
</script>

<Stack gap={6}>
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

  {#if limits}
    <SettingsSection
      title="Limits"
      description={`Standard für alle ohne eigenes Limit: ${defaultLabel(limits.default_limit)}.`}
    >
      {#snippet actions()}
        <Button variant="outline" size="sm" onclick={() => edit('default')}>
          Standardlimit ändern
        </Button>
      {/snippet}
      <Stack as="ul" gap={0}>
        {#each users as user (user.id)}
          {@const u = of(user.id)}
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
              <Text variant="label">{user.display_name}</Text>
              <Text variant="sm" tone="muted">
                {aiUsageLabel(u.used, u.limit)}{u.has_own_limit ? ' · eigenes Limit' : ''}
              </Text>
            </Stack>
            <Button
              variant="outline"
              size="sm"
              aria-label={`KI-Limit von ${user.display_name} ändern`}
              onclick={() => edit(user)}
            >
              Ändern
            </Button>
          </Stack>
        {/each}
      </Stack>
    </SettingsSection>
  {/if}
</Stack>

{#if open && limits && editing}
  {#if editing === 'default'}
    <AiLimitDialog
      bind:open
      title="KI-Standardlimit"
      description="Gilt für alle ohne eigenes Limit."
      value={limits.default_limit}
      {save}
    />
  {:else}
    {@const u = of(editing.id)}
    <AiLimitDialog
      bind:open
      title={`KI-Limit von ${editing.display_name}`}
      description={`Diesen Monat genutzt: ${u.used}.`}
      value={u.has_own_limit ? u.limit : undefined}
      withDefault
      {save}
    />
  {/if}
{/if}
