<script lang="ts">
  import { api, errorMessage, type Share } from '$lib/api';
  import { Alert } from '$lib/components/ui/alert';
  import { Badge } from '$lib/components/ui/badge';
  import { Button } from '$lib/components/ui/button';
  import { Stack } from '$lib/components/ui/stack';
  import { Text } from '$lib/components/ui/typography';
  import { ConfirmDialog, CopyField } from '$lib/components/patterns';
  import { formatDateTime } from '$lib/utils';
  import { absoluteUrl, isActive } from './share-model';

  type Props = { share: Share; onchange: (share: Share) => void };

  let { share, onchange }: Props = $props();

  let error = $state('');
  let confirmOpen = $state(false);

  const active = $derived(isActive(share));
  const name = $derived(share.label || share.slug);

  async function revoke() {
    error = '';
    try {
      await api.shares.revoke(share.recipe_id, share.id);
      onchange({ ...share, revoked_at: new Date().toISOString() });
    } catch (e) {
      error = errorMessage(e);
    }
  }
</script>

<li class={active ? '' : 'opacity-60'}>
  <Stack gap={2}>
    <Stack direction="row" gap={2} wrap align="center">
      <Badge variant={share.kind === 'public' ? 'butter' : 'primary'}>
        {share.kind === 'public' ? 'Öffentlich' : 'Intern'}
      </Badge>
      {#if !active}<Badge>{share.revoked_at ? 'Widerrufen' : 'Abgelaufen'}</Badge>{/if}
      <Text as="span" variant="label">{name}</Text>
      <Text as="span" variant="sm" tone="muted">
        {share.expires_at ? `läuft ab ${formatDateTime(share.expires_at)}` : 'läuft nie ab'}
      </Text>
    </Stack>
    {#if error}<Alert>{error}</Alert>{/if}
    {#if active}
      <CopyField label={`Link ${name}`} value={absoluteUrl(share.url)} shareTitle="Rezept teilen" />
      <Stack direction="row" gap={2} wrap align="center" justify="between">
        <Button
          variant="ghost"
          size="sm"
          class="text-destructive"
          onclick={() => (confirmOpen = true)}
        >
          Widerrufen
        </Button>
      </Stack>
    {/if}
  </Stack>
</li>

<ConfirmDialog
  bind:open={confirmOpen}
  title="Link widerrufen?"
  description={`„${name}“ funktioniert danach nicht mehr. Wer ihn schon hat, kommt nicht mehr ans Rezept.`}
  confirmLabel="Link widerrufen"
  destructive
  onconfirm={revoke}
/>
