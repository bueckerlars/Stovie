<script lang="ts">
  import { onMount } from 'svelte';
  import { api, errorMessage, type ApiToken, type McpScope } from '$lib/api';
  import { Alert } from '$lib/components/ui/alert';
  import { Button } from '$lib/components/ui/button';
  import { Card } from '$lib/components/ui/card';
  import { Form } from '$lib/components/ui/form';
  import { Icon } from '$lib/components/ui/icon';
  import { Input } from '$lib/components/ui/input';
  import { Select } from '$lib/components/ui/select';
  import { Stack } from '$lib/components/ui/stack';
  import { Text } from '$lib/components/ui/typography';
  import {
    ConfirmDialog,
    CopyField,
    FormField,
    ResponsiveDialog,
    SettingsSection
  } from '$lib/components/patterns';
  import { relativeTime } from '$lib/utils';
  import { formAction } from '../form-action.svelte';
  import McpScopePicker from './mcp-scope-picker.svelte';
  import { scopeLabels } from './mcp-scopes';

  let items = $state<ApiToken[]>([]);
  let allowed = $state<McpScope[]>([]);
  let endpoint = $state('');
  let error = $state('');
  /** The raw token is only returned on creation. */
  let secret = $state('');
  let secretOf = $state('');

  let open = $state(false);
  /** The token being edited; null while creating. */
  let editing = $state<ApiToken | null>(null);
  let name = $state('');
  let days = $state('90');
  let scopes = $state<McpScope[]>([]);

  let revoking = $state<ApiToken | null>(null);
  let confirmOpen = $state(false);

  const command = $derived(
    `claude mcp add --transport http stovie ${endpoint} --header "Authorization: Bearer ${secret}"`
  );

  onMount(async () => {
    try {
      ({ items, allowed_scopes: allowed, endpoint } = await api.tokens.list());
    } catch (e) {
      error = errorMessage(e);
    }
  });

  function show(token: ApiToken | null) {
    editing = token;
    name = '';
    days = '90';
    scopes = token ? [...token.scopes] : allowed.includes('mcp:read') ? ['mcp:read'] : [];
    open = true;
  }

  const save = formAction(async () => {
    if (editing) {
      const updated = await api.tokens.update(editing.id, scopes);
      items = items.map((t) => (t.id === updated.id ? updated : t));
    } else {
      const { token, ...created } = await api.tokens.create({
        name: name.trim(),
        scopes,
        expires_in_days: days === 'never' ? null : Number(days)
      });
      items = [created, ...items];
      secret = token;
      secretOf = created.id;
    }
    open = false;
  });

  async function revoke() {
    if (!revoking) return;
    error = '';
    const id = revoking.id;
    try {
      await api.tokens.revoke(id);
      items = items.filter((t) => t.id !== id);
      if (id === secretOf) secret = '';
    } catch (e) {
      error = errorMessage(e);
    }
  }

  const expiry = (t: ApiToken) =>
    !t.expires_at
      ? 'läuft nie ab'
      : new Date(t.expires_at) < new Date()
        ? 'abgelaufen'
        : `läuft ${relativeTime(t.expires_at)} ab`;
</script>

<SettingsSection
  title="MCP-Zugriff"
  description="KI-Programme wie Claude Code greifen mit einem Token auf deine Rezepte zu. Jedes Token darf nur, was du ihm erlaubst."
>
  {#snippet actions()}
    <Button size="sm" disabled={allowed.length === 0} onclick={() => show(null)}>
      <Icon name="plus" size="sm" />Neues Token
    </Button>
  {/snippet}
  <Stack gap={3}>
    {#if error}<Alert>{error}</Alert>{/if}
    {#if endpoint && allowed.length === 0}
      <Text tone="muted">Der Admin hat MCP für dein Konto gesperrt.</Text>
    {/if}
    {#if endpoint}
      <Text variant="sm" tone="muted">Adresse des Servers</Text>
      <CopyField label="Adresse des MCP-Servers" value={endpoint} />
    {/if}
    {#if secret}
      <Card tone="butter" class="p-3">
        <Stack gap={2}>
          <Text variant="sm">Das Token wird nur jetzt angezeigt.</Text>
          <CopyField label="Token" value={secret} />
          <Text variant="sm">Einrichtung in Claude Code:</Text>
          <CopyField label="Befehl für Claude Code" value={command} />
        </Stack>
      </Card>
    {/if}
    <Stack as="ul" gap={0}>
      {#each items as token (token.id)}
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
            <Text variant="label">{token.name}</Text>
            <Text variant="sm" tone="muted">{scopeLabels(token.scopes)}</Text>
            <Text variant="sm" tone="muted">
              {expiry(token)} · {token.last_used_at
                ? `zuletzt benutzt ${relativeTime(token.last_used_at)}`
                : 'noch nie benutzt'}
            </Text>
          </Stack>
          <Stack direction="row" gap={2}>
            <Button
              variant="outline"
              size="sm"
              aria-label={`Rechte von ${token.name} ändern`}
              onclick={() => show(token)}
            >
              Rechte
            </Button>
            <Button
              variant="destructive"
              size="sm"
              aria-label={`${token.name} widerrufen`}
              onclick={() => {
                revoking = token;
                confirmOpen = true;
              }}
            >
              Widerrufen
            </Button>
          </Stack>
        </Stack>
      {/each}
    </Stack>
  </Stack>
</SettingsSection>

<ResponsiveDialog
  bind:open
  title={editing ? `Rechte von ${editing.name}` : 'Neues Token'}
  description="Änderungen gelten sofort."
>
  <Form onsubmit={save.submit} id="mcp-token-form" class="px-6">
    <Stack gap={4}>
      {#if save.error}<Alert>{save.error}</Alert>{/if}
      {#if !editing}
        <FormField label="Name" id="mcp_name" help="Zum Beispiel das Gerät oder Programm.">
          {#snippet children(props)}
            <Input {...props} bind:value={name} required maxlength={80} autocomplete="off" />
          {/snippet}
        </FormField>
        <FormField label="Gültig für" id="mcp_days">
          {#snippet children(props)}
            <Select {...props} bind:value={days}>
              <option value="30">30 Tage</option>
              <option value="90">90 Tage</option>
              <option value="365">1 Jahr</option>
              <option value="never">Ohne Ablauf</option>
            </Select>
          {/snippet}
        </FormField>
      {/if}
      <McpScopePicker id="token" {allowed} bind:selected={scopes} />
    </Stack>
  </Form>
  {#snippet footer()}
    <Button variant="secondary" onclick={() => (open = false)}>Abbrechen</Button>
    <Button type="submit" form="mcp-token-form" disabled={save.pending || scopes.length === 0}>
      {editing ? 'Speichern' : 'Token erstellen'}
    </Button>
  {/snippet}
</ResponsiveDialog>

<ConfirmDialog
  bind:open={confirmOpen}
  title="Token widerrufen?"
  description={`${revoking?.name ?? ''} verliert sofort den Zugriff.`}
  confirmLabel="Widerrufen"
  destructive
  onconfirm={revoke}
/>
