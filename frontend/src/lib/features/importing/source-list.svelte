<script lang="ts">
  import { api, errorMessage, type ImportSource } from '$lib/api';
  import { Alert } from '$lib/components/ui/alert';
  import { Icon } from '$lib/components/ui/icon';
  import { Image } from '$lib/components/ui/image';
  import { Link } from '$lib/components/ui/link';
  import { Stack } from '$lib/components/ui/stack';
  import { Text } from '$lib/components/ui/typography';

  type Props = { sources: ImportSource[] };

  let { sources }: Props = $props();

  const texts = $state<Record<string, string>>({});

  let error = $state('');

  /** Not a plain link: a navigation would not renew an expired session and could replace the form. */
  async function download(event: MouseEvent, source: ImportSource) {
    event.preventDefault();
    error = '';
    try {
      const url = URL.createObjectURL(await api.importing.sourceBlob(source.url));
      const link = document.createElement('a');
      link.href = url;
      link.download = 'rezept.pdf';
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 10_000);
    } catch (e) {
      error = errorMessage(e);
    }
  }

  $effect(() => {
    for (const s of sources) {
      if (s.kind !== 'text' || s.id in texts) continue;
      texts[s.id] = '';
      api.importing
        .sourceText(s.url)
        .then((text) => (texts[s.id] = text))
        .catch(() => (texts[s.id] = 'Der Text konnte nicht geladen werden.'));
    }
  });
</script>

<Stack gap={3}>
  {#if error}<Alert>{error}</Alert>{/if}
  {#each sources as source (source.id)}
    {#if source.kind === 'url'}
      <Text variant="sm">
        <Link href={source.url} target="_blank" rel="noopener noreferrer">
          {source.url}<Icon name="external-link" size="sm" class="ml-1 inline" />
        </Link>
      </Text>
    {:else if source.kind === 'text'}
      <Text variant="sm" class="whitespace-pre-line">{texts[source.id] ?? ''}</Text>
    {:else if source.kind === 'pdf'}
      <Text variant="sm">
        <Link href={source.url} download onclick={(e: MouseEvent) => download(e, source)}>
          <Icon name="download" size="sm" class="mr-1 inline" />PDF herunterladen
        </Link>
      </Text>
    {:else}
      <Image
        src={source.url}
        alt={`Seite ${source.page_no ?? 1}`}
        class="aspect-auto object-contain"
      />
    {/if}
  {/each}
</Stack>
