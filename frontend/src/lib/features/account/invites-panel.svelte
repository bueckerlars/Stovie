<script lang="ts">
  import { onMount } from 'svelte';
  import { api, errorMessage, type Invite, type Role } from '$lib/api';
  import { Alert } from '$lib/components/ui/alert';
  import { Badge } from '$lib/components/ui/badge';
  import { Button } from '$lib/components/ui/button';
  import { Card } from '$lib/components/ui/card';
  import { Form } from '$lib/components/ui/form';
  import { Icon } from '$lib/components/ui/icon';
  import { Input } from '$lib/components/ui/input';
  import { Select } from '$lib/components/ui/select';
  import { Stack } from '$lib/components/ui/stack';
  import { Text } from '$lib/components/ui/typography';
  import {
    CopyField,
    FormField,
    ResponsiveDialog,
    SettingsSection
  } from '$lib/components/patterns';
  import { relativeTime } from '$lib/utils';
  import { formAction } from '../form-action.svelte';

  let invites = $state<Invite[]>([]);
  /** Invite links are only returned on creation (the server keeps a hash), so remember them here. */
  let links = $state<Record<string, string>>({});
  let error = $state('');
  let open = $state(false);
  let role = $state<Role>('member');
  let email = $state('');
  let days = $state('7');

  onMount(async () => {
    try {
      invites = (await api.admin.invites()).items;
    } catch (e) {
      error = errorMessage(e);
    }
  });

  const create = formAction(async () => {
    const { link, ...invite } = await api.admin.createInvite({
      role,
      email: email.trim() || undefined,
      expires_in_days: Number(days)
    });
    invites = [invite, ...invites];
    links[invite.id] = link;
    open = false;
    email = '';
  });

  async function revoke(invite: Invite) {
    error = '';
    try {
      await api.admin.revokeInvite(invite.id);
      invites = invites.map((i) =>
        i.id === invite.id ? { ...i, revoked_at: new Date().toISOString() } : i
      );
    } catch (e) {
      error = errorMessage(e);
    }
  }

  const statusOf = (i: Invite) =>
    i.used_at
      ? 'Eingelöst'
      : i.revoked_at
        ? 'Widerrufen'
        : new Date(i.expires_at) < new Date()
          ? 'Abgelaufen'
          : null;
</script>

<SettingsSection
  title="Einladungen"
  description="Den Link per Messenger schicken. Wer ihn öffnet, legt sich selbst ein Konto an."
>
  {#snippet actions()}
    <Button size="sm" onclick={() => (open = true)}>
      <Icon name="plus" size="sm" />Person einladen
    </Button>
  {/snippet}
  {#if error}<Alert class="mb-3">{error}</Alert>{/if}
  <Stack gap={3}>
    {#each invites as invite (invite.id)}
      {@const closed = statusOf(invite)}
      <Card tone={closed ? 'default' : 'butter'} class="p-3">
        <Stack gap={2}>
          <Stack direction="row" justify="between" gap={2} wrap align="center">
            <Text variant="label">
              Einladung als {invite.role === 'admin' ? 'Admin' : 'Mitglied'}{invite.email
                ? ` für ${invite.email}`
                : ''}
            </Text>
            {#if closed}
              <Badge>{closed}</Badge>
            {:else}
              <Text variant="sm">läuft {relativeTime(invite.expires_at)} ab · einmal nutzbar</Text>
            {/if}
          </Stack>
          {#if !closed}
            {#if links[invite.id]}
              <CopyField
                label="Einladungslink"
                value={links[invite.id]}
                shareTitle="Einladung zu Stovie"
              />
            {:else}
              <Text variant="sm">Der Link wird nur direkt nach dem Erstellen angezeigt.</Text>
            {/if}
            <div>
              <Button variant="ghost" size="sm" onclick={() => revoke(invite)}>Widerrufen</Button>
            </div>
          {/if}
        </Stack>
      </Card>
    {:else}
      <Text tone="muted">Noch keine Einladungen.</Text>
    {/each}
  </Stack>
</SettingsSection>

<ResponsiveDialog
  bind:open
  title="Person einladen"
  description="Du bekommst einen Link, den du selbst weitergibst."
>
  <Form onsubmit={create.submit} id="invite-form" class="px-6">
    <Stack gap={4}>
      {#if create.error}<Alert>{create.error}</Alert>{/if}
      <FormField label="Rolle" id="invite_role">
        {#snippet children(props)}
          <Select {...props} bind:value={role}>
            <option value="member">Mitglied</option>
            <option value="admin">Admin</option>
          </Select>
        {/snippet}
      </FormField>
      <FormField
        label="E-Mail (optional)"
        id="invite_email"
        help="Nur diese Adresse kann den Link einlösen."
      >
        {#snippet children(props)}
          <Input {...props} type="email" bind:value={email} autocomplete="off" />
        {/snippet}
      </FormField>
      <FormField label="Gültig für" id="invite_days">
        {#snippet children(props)}
          <Select {...props} bind:value={days}>
            <option value="1">1 Tag</option>
            <option value="7">7 Tage</option>
            <option value="30">30 Tage</option>
          </Select>
        {/snippet}
      </FormField>
    </Stack>
  </Form>
  {#snippet footer()}
    <Button variant="secondary" onclick={() => (open = false)}>Abbrechen</Button>
    <Button type="submit" form="invite-form" disabled={create.pending}>Link erstellen</Button>
  {/snippet}
</ResponsiveDialog>
