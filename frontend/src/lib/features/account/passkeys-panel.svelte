<script lang="ts">
  import { onMount } from 'svelte';
  import { api, errorMessage, type Passkey } from '$lib/api';
  import { Alert } from '$lib/components/ui/alert';
  import { Button } from '$lib/components/ui/button';
  import { Form } from '$lib/components/ui/form';
  import { Icon } from '$lib/components/ui/icon';
  import { Input } from '$lib/components/ui/input';
  import { Stack } from '$lib/components/ui/stack';
  import { Text } from '$lib/components/ui/typography';
  import {
    ConfirmDialog,
    FormField,
    PasswordField,
    ResponsiveDialog,
    SettingsSection
  } from '$lib/components/patterns';
  import { describeUserAgent, relativeTime } from '$lib/utils';
  import { createPasskey, passkeysSupported } from '$lib/utils/passkey';
  import { formAction } from '../form-action.svelte';

  const supported = passkeysSupported();

  let items = $state<Passkey[]>([]);
  let error = $state('');

  let open = $state(false);
  let name = $state('');
  let password = $state('');

  let removing = $state<Passkey | null>(null);
  let confirmOpen = $state(false);

  onMount(async () => {
    try {
      items = await api.me.passkeys();
    } catch (e) {
      error = errorMessage(e);
    }
  });

  function show() {
    name = describeUserAgent(navigator.userAgent);
    password = '';
    open = true;
  }

  const add = formAction(async () => {
    const credential = await createPasskey(await api.me.passkeyOptions(password));
    if (!credential) return; // cancelled, the dialog stays open
    items = [await api.me.addPasskey({ name: name.trim(), credential }), ...items];
    open = false;
  });

  async function remove() {
    if (!removing) return;
    error = '';
    const id = removing.id;
    try {
      await api.me.deletePasskey(id);
      items = items.filter((p) => p.id !== id);
    } catch (e) {
      error = errorMessage(e);
    }
  }
</script>

<SettingsSection
  title="Passkeys"
  description="Melde dich mit Fingerabdruck, Gesicht oder Geräte-PIN an. Dein Passwort gilt weiter."
>
  {#snippet actions()}
    <Button size="sm" disabled={!supported} onclick={show}>
      <Icon name="plus" size="sm" />Passkey hinzufügen
    </Button>
  {/snippet}
  <Stack gap={3}>
    {#if error}<Alert>{error}</Alert>{/if}
    {#if !supported}<Text tone="muted">Dieser Browser unterstützt keine Passkeys.</Text>{/if}
    <Stack as="ul" gap={0}>
      {#each items as passkey (passkey.id)}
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
            <Text variant="label">{passkey.name}</Text>
            <Text variant="sm" tone="muted">
              hinzugefügt {relativeTime(passkey.created_at)} · {passkey.last_used_at
                ? `zuletzt benutzt ${relativeTime(passkey.last_used_at)}`
                : 'noch nie benutzt'}
            </Text>
          </Stack>
          <Button
            variant="destructive"
            size="sm"
            aria-label={`${passkey.name} entfernen`}
            onclick={() => {
              removing = passkey;
              confirmOpen = true;
            }}
          >
            Entfernen
          </Button>
        </Stack>
      {/each}
    </Stack>
  </Stack>
</SettingsSection>

<ResponsiveDialog
  bind:open
  title="Passkey hinzufügen"
  description="Danach fragt dein Gerät nach Fingerabdruck, Gesicht oder PIN."
>
  <Form onsubmit={add.submit} id="passkey-form" class="px-6">
    <Stack gap={4}>
      {#if add.error}<Alert>{add.error}</Alert>{/if}
      <FormField label="Name" id="passkey_name" help="Zum Beispiel das Gerät.">
        {#snippet children(props)}
          <Input {...props} bind:value={name} required maxlength={80} autocomplete="off" />
        {/snippet}
      </FormField>
      <PasswordField
        label="Aktuelles Passwort"
        id="passkey_password"
        bind:value={password}
        autocomplete="current-password"
      />
    </Stack>
  </Form>
  {#snippet footer()}
    <Button variant="secondary" onclick={() => (open = false)}>Abbrechen</Button>
    <Button type="submit" form="passkey-form" disabled={add.pending || !name.trim()}>Weiter</Button>
  {/snippet}
</ResponsiveDialog>

<ConfirmDialog
  bind:open={confirmOpen}
  title="Passkey entfernen?"
  description={`Mit „${removing?.name ?? ''}“ kannst du dich dann nicht mehr anmelden. Lösche den Eintrag auch in deinem Passwort-Manager.`}
  confirmLabel="Entfernen"
  destructive
  onconfirm={remove}
/>
