<script lang="ts">
  import { onMount } from 'svelte';
  import { api, errorMessage, type ApiToken } from '$lib/api';
  import { Alert } from '$lib/components/ui/alert';
  import { Button } from '$lib/components/ui/button';
  import { Card } from '$lib/components/ui/card';
  import { Form } from '$lib/components/ui/form';
  import { Input } from '$lib/components/ui/input';
  import { Link } from '$lib/components/ui/link';
  import { Select } from '$lib/components/ui/select';
  import { Stack } from '$lib/components/ui/stack';
  import { Text } from '$lib/components/ui/typography';
  import { ConfirmDialog, CopyField, FormField, SettingsSection } from '$lib/components/patterns';
  import { relativeTime } from '$lib/utils';
  import { formAction } from '../form-action.svelte';

  const GUIDE = 'https://github.com/bueckerlars/Stovie/blob/main/docs/ios-shortcut.md';
  const origin = typeof location === 'undefined' ? '' : location.origin;
  // A top-level navigation: the session cookie works and the page never calls the API cross-origin.
  const bookmarklet = `javascript:void(open('${origin}/import?url='+encodeURIComponent(location.href)))`;

  let name = $state('iPhone');
  let days = $state('365');
  /** The raw token is only returned on creation. */
  let secret = $state('');
  let secretOf = $state('');

  const create = formAction(async () => {
    const { token, ...created } = await api.tokens.create({
      name: name.trim(),
      scopes: ['imports:create'],
      expires_in_days: days === 'never' ? null : Number(days)
    });
    secret = token;
    secretOf = created.id;
    tokens = [created, ...tokens];
  });

  // Listed here too: the MCP section shows all tokens, but is missing when that module is off.
  let tokens = $state<ApiToken[]>([]);
  let tokenError = $state('');
  let revoking = $state<ApiToken | null>(null);
  let confirmOpen = $state(false);

  onMount(async () => {
    try {
      const { items } = await api.tokens.list();
      tokens = items.filter((t) => t.scopes.includes('imports:create'));
    } catch (e) {
      tokenError = errorMessage(e);
    }
  });

  async function revoke() {
    if (!revoking) return;
    const { id } = revoking;
    tokenError = '';
    try {
      await api.tokens.revoke(id);
      tokens = tokens.filter((t) => t.id !== id);
      if (id === secretOf) secret = '';
    } catch (e) {
      tokenError = errorMessage(e);
    }
  }
</script>

<SettingsSection
  title="Vom Handy und Browser importieren"
  description="Rezepte aus anderen Apps und Webseiten direkt an Stovie schicken."
>
  <Stack gap={5}>
    <Stack gap={2}>
      <Text variant="label">Android</Text>
      <Text variant="sm" tone="muted">
        Installiere Stovie über das Browser-Menü als App. Danach steht Stovie im Teilen-Menü für
        Links, Texte, Fotos und PDFs.
      </Text>
    </Stack>

    <Stack gap={2}>
      <Text variant="label">Browser</Text>
      <Text variant="sm" tone="muted">
        Zieh diesen Link in deine Lesezeichenleiste. Ein Klick darauf importiert die geöffnete
        Seite.
      </Text>
      <Link
        href={bookmarklet}
        class="self-start rounded-md border border-input px-3 py-2 no-underline"
        onclick={(e) => e.preventDefault()}
      >
        Zu Stovie
      </Link>
    </Stack>

    <Stack gap={2}>
      <Text variant="label">iPhone und iPad</Text>
      <Text variant="sm" tone="muted">
        Der Kurzbefehl „Zu Stovie“ schickt Links und Fotos mit einem eigenen Token, das nur Importe
        anlegen darf. <Link href={GUIDE} target="_blank" rel="noreferrer">
          Anleitung zum Kurzbefehl
        </Link>
      </Text>
      {#if secret}
        <Card tone="butter" class="p-3">
          <Stack gap={2}>
            <Text variant="sm">Das Token wird nur jetzt angezeigt.</Text>
            <CopyField label="Server-Adresse" value={origin} />
            <CopyField label="Token für den Kurzbefehl" value={secret} />
          </Stack>
        </Card>
      {:else}
        <Form onsubmit={create.submit}>
          <Stack gap={3}>
            {#if create.error}<Alert>{create.error}</Alert>{/if}
            <Stack direction="row" gap={3} wrap align="end">
              <FormField label="Name" id="capture_name">
                {#snippet children(props)}
                  <Input {...props} bind:value={name} required maxlength={80} autocomplete="off" />
                {/snippet}
              </FormField>
              <FormField label="Gültig für" id="capture_days">
                {#snippet children(props)}
                  <Select {...props} bind:value={days}>
                    <option value="30">30 Tage</option>
                    <option value="90">90 Tage</option>
                    <option value="365">1 Jahr</option>
                    <option value="never">Ohne Ablauf</option>
                  </Select>
                {/snippet}
              </FormField>
              <Button type="submit" disabled={create.pending}>Token erstellen</Button>
            </Stack>
          </Stack>
        </Form>
      {/if}
      {#if tokenError}<Alert>{tokenError}</Alert>{/if}
      {#each tokens as token (token.id)}
        <Stack direction="row" gap={3} align="center" justify="between" wrap>
          <Text variant="sm">
            {token.name} · {token.last_used_at
              ? `zuletzt benutzt ${relativeTime(token.last_used_at)}`
              : 'noch nie benutzt'}
          </Text>
          <Button
            variant="destructive"
            size="sm"
            aria-label={`Import-Token ${token.name} widerrufen`}
            onclick={() => {
              revoking = token;
              confirmOpen = true;
            }}
          >
            Widerrufen
          </Button>
        </Stack>
      {/each}
    </Stack>
  </Stack>
</SettingsSection>

<ConfirmDialog
  bind:open={confirmOpen}
  title="Token widerrufen?"
  description={`${revoking?.name ?? ''} verliert sofort den Zugriff.`}
  confirmLabel="Widerrufen"
  destructive
  onconfirm={revoke}
/>
