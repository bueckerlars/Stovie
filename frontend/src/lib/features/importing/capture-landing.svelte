<script lang="ts">
  import { onMount } from 'svelte';
  import { goto } from '$app/navigation';
  import { resolve } from '$app/paths';
  import { api, errorMessage, type ImportInput } from '$lib/api';
  import { Alert } from '$lib/components/ui/alert';
  import { Button } from '$lib/components/ui/button';
  import { Container } from '$lib/components/ui/container';
  import { Icon } from '$lib/components/ui/icon';
  import { Stack } from '$lib/components/ui/stack';
  import { Text } from '$lib/components/ui/typography';
  import { PageHeader } from '$lib/components/patterns';
  import { downscale } from '$lib/utils/image-resize';
  import { capabilities } from '../capabilities.svelte';
  import { MAX_SHARED_FILES, readShared, toSubmission } from './share-payload';
  import { openJob } from './start-import';

  /** `?share=1`: the service worker kept a share in the Cache API; else the bookmarklet's `?url=`. */
  let { query }: { query: Pick<URLSearchParams, 'get'> } = $props();

  // Written by src/service-worker.ts.
  const SHARE_CACHE = 'share';
  const SHARED = '/shared';

  const NEEDS = {
    url: 'recipes.import_url',
    text: 'ai.import_text',
    image: 'ai.import_image',
    pdf: 'ai.import_pdf'
  } as const;

  let input = $state<ImportInput | null>(null);
  let ready = $state(false);
  let loading = $state(false);
  let error = $state('');

  const kind = $derived(
    !input
      ? null
      : 'url' in input
        ? 'url'
        : 'text' in input
          ? 'text'
          : input.files.some((f) => f.type === 'application/pdf')
            ? 'pdf'
            : 'image'
  );
  const blocked = $derived(
    !kind
      ? ''
      : capabilities.current[NEEDS[kind]] !== true
        ? 'Für Fotos und Text ist ein KI-Modell nötig.'
        : input && 'files' in input && input.files.length > MAX_SHARED_FILES
          ? `Höchstens ${MAX_SHARED_FILES} Dateien pro Rezept.`
          : ''
  );

  onMount(async () => {
    try {
      const hit = query.get('share') ? await (await caches.open(SHARE_CACHE)).match(SHARED) : null;
      const source = hit ? await hit.formData() : query;
      input = toSubmission(readShared(source));
    } catch {
      input = null;
    }
    ready = true;
  });

  async function forget() {
    if (query.get('share')) await caches.delete(SHARE_CACHE).catch(() => false);
  }

  async function submit() {
    if (!input) return;
    loading = true;
    error = '';
    try {
      const payload =
        'files' in input
          ? {
              files: await Promise.all(
                input.files.map((f) =>
                  f instanceof File && f.type.startsWith('image/') ? downscale(f) : f
                )
              )
            }
          : input;
      const job = await api.importing.submit(payload);
      await forget(); // before navigating: `query` follows the address
      await openJob(job.id);
    } catch (e) {
      error = errorMessage(e);
    } finally {
      loading = false;
    }
  }

  async function cancel() {
    await forget();
    await goto(resolve('/'));
  }
</script>

<Container padded>
  <Stack gap={6} class="max-w-xl">
    <PageHeader
      title="Rezept importieren"
      description="Geteilt oder per Lesezeichen an Stovie geschickt."
    />
    {#if ready}
      {#if !input}
        <Text tone="muted">Hier ist nichts zum Importieren angekommen.</Text>
      {:else if 'url' in input}
        <Text class="break-all">{input.url}</Text>
      {:else if 'text' in input}
        <Text class="line-clamp-6 whitespace-pre-wrap">{input.text}</Text>
      {:else}
        <Text>{input.files.length === 1 ? '1 Datei' : `${input.files.length} Dateien`}</Text>
      {/if}
      {#if blocked}<Alert>{blocked}</Alert>{/if}
      {#if error}<Alert>{error}</Alert>{/if}
      <Stack direction="row" gap={3} justify="end">
        <Button variant="ghost" disabled={loading} onclick={cancel}>Abbrechen</Button>
        {#if input}
          <Button disabled={loading || !!blocked} onclick={submit}>
            <Icon name="download" size="sm" />{loading ? 'Wird gesendet …' : 'Importieren'}
          </Button>
        {/if}
      </Stack>
    {/if}
  </Stack>
</Container>
