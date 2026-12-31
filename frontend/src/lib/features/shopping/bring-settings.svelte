<script lang="ts">
  import { tick } from 'svelte';
  import { api, errorMessage, type BringConnection, type BringList } from '$lib/api';
  import { Alert } from '$lib/components/ui/alert';
  import { Button } from '$lib/components/ui/button';
  import { Form } from '$lib/components/ui/form';
  import { Input } from '$lib/components/ui/input';
  import { Link } from '$lib/components/ui/link';
  import { Select } from '$lib/components/ui/select';
  import { Stack } from '$lib/components/ui/stack';
  import { Text } from '$lib/components/ui/typography';
  import { ConfirmDialog, FormField, SettingsSection } from '$lib/components/patterns';
  import { formAction } from '../form-action.svelte';

  const RESET = 'https://web.getbring.com/app/settings/resetpassword';

  let connection = $state<BringConnection | null>(null);
  let loadError = $state('');
  let email = $state('');
  let password = $state('');
  /** Set while the user picks a list: after the login, or to change it. */
  let lists = $state<BringList[] | null>(null);
  let listId = $state('');
  let confirmOpen = $state(false);
  let section = $state<HTMLElement>();

  $effect(() => {
    api.shopping.connection().then(
      async (found) => {
        connection = found;
        await tick();
        // Coming from the dialog's link: what loaded above has moved the section since.
        if (location.hash === '#bring') section?.scrollIntoView();
      },
      (e) => (loadError = errorMessage(e))
    );
  });

  function choose(found: BringList[]) {
    lists = found;
    listId = (found.find((l) => l.id === connection?.list?.id) ?? found[0])?.id ?? '';
  }

  const login = formAction(async () => choose(await api.shopping.test({ email, password })));
  const change = formAction(async () => choose(await api.shopping.lists()));
  const save = formAction(async () => {
    connection = await api.shopping.connect(
      listId,
      connection?.connected ? undefined : { email, password }
    );
    lists = null;
    password = '';
  });
  const disconnect = formAction(async () => {
    await api.shopping.disconnect();
    connection = { connected: false, email: null, list: null };
    lists = null;
  });

  const error = $derived(
    loadError || login.error || change.error || save.error || disconnect.error
  );
</script>

<div bind:this={section} id="bring" class="scroll-mt-6">
  <SettingsSection
    title="Bring!"
    description="Schickt die Zutaten eines Rezepts auf deine Einkaufsliste in Bring!. Die Verbindung gilt nur für dich."
  >
    <Stack gap={4} class="max-w-md">
      {#if error}<Alert>{error}</Alert>{/if}
      {#if lists}
        <Form onsubmit={save.submit}>
          <Stack gap={4}>
            <FormField label="Einkaufsliste" id="bring_list">
              {#snippet children(props)}
                <Select {...props} bind:value={listId} required>
                  {#each lists as list (list.id)}
                    <option value={list.id}>{list.name}</option>
                  {/each}
                </Select>
              {/snippet}
            </FormField>
            <Stack direction="row" gap={2} wrap>
              <Button type="submit" disabled={save.pending || !listId}>Speichern</Button>
              <Button variant="ghost" onclick={() => (lists = null)}>Abbrechen</Button>
            </Stack>
          </Stack>
        </Form>
      {:else if connection?.connected}
        <Text>
          Verbunden als {connection.email}. Zutaten gehen an „{connection.list?.name}“.
        </Text>
        <Stack direction="row" gap={2} wrap>
          <Button variant="outline" disabled={change.pending} onclick={change.submit}>
            Andere Liste wählen
          </Button>
          <Button variant="destructive" onclick={() => (confirmOpen = true)}>Trennen</Button>
        </Stack>
      {:else if connection}
        <Form onsubmit={login.submit}>
          <Stack gap={4}>
            <FormField label="E-Mail bei Bring!" id="bring_email">
              {#snippet children(props)}
                <Input {...props} type="email" bind:value={email} autocomplete="off" required />
              {/snippet}
            </FormField>
            <FormField
              label="Passwort bei Bring!"
              id="bring_password"
              help="Wird verschlüsselt auf deinem Stovie-Server gespeichert."
            >
              {#snippet children(props)}
                <Input
                  {...props}
                  type="password"
                  bind:value={password}
                  autocomplete="off"
                  required
                />
              {/snippet}
            </FormField>
            <Text variant="sm" tone="muted">
              Du meldest dich bei Bring! mit Google oder Apple an? Dann <Link
                href={RESET}
                target="_blank"
                rel="noopener noreferrer"
              >
                lege dort zuerst ein Passwort an
              </Link>.
            </Text>
            <div>
              <Button type="submit" disabled={login.pending}>
                {login.pending ? 'Wird geprüft …' : 'Verbindung testen'}
              </Button>
            </div>
          </Stack>
        </Form>
      {/if}
    </Stack>
  </SettingsSection>
</div>

<ConfirmDialog
  bind:open={confirmOpen}
  title="Bring! trennen?"
  description="Stovie löscht deine Zugangsdaten. Deine Listen in Bring! bleiben, wie sie sind."
  confirmLabel="Trennen"
  destructive
  onconfirm={disconnect.submit}
/>
