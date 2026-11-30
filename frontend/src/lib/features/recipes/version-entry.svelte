<script lang="ts">
  import type { RecipeVersion } from '$lib/api';
  import { Badge } from '$lib/components/ui/badge';
  import { Button } from '$lib/components/ui/button';
  import { Icon } from '$lib/components/ui/icon';
  import { Stack } from '$lib/components/ui/stack';
  import { Text } from '$lib/components/ui/typography';
  import { formatDateTime } from '$lib/utils';

  type Props = {
    version: RecipeVersion;
    busy?: boolean;
    /** The current version's title; a version's own title is shown only when it differs. */
    currentTitle?: string;
    onrestore: (version: RecipeVersion) => void;
  };

  let { version, busy = false, currentTitle, onrestore }: Props = $props();
</script>

<Stack
  as="li"
  direction="row"
  gap={3}
  align="center"
  wrap
  class="border-t border-border py-3 first:border-t-0"
>
  <Stack gap={0} class="min-w-48 flex-1">
    <Stack direction="row" gap={2} align="center" wrap>
      <Badge variant="plum">v{version.version_no}</Badge>
      <Text as="span" variant="label">{formatDateTime(version.created_at)}</Text>
      {#if version.editor_name}
        <Text as="span" variant="sm" tone="muted">· {version.editor_name}</Text>
      {/if}
      {#if version.is_current}<Badge variant="herb">Aktuell</Badge>{/if}
    </Stack>
    {#if currentTitle !== undefined && version.title !== currentTitle}
      <Text variant="sm">„{version.title}“</Text>
    {/if}
    {#if version.change_summary}
      <Text variant="sm" tone="muted">{version.change_summary}</Text>
    {/if}
  </Stack>
  {#if !version.is_current}
    <Button
      variant="outline"
      size="sm"
      disabled={busy}
      aria-label={`Fassung ${version.version_no} wiederherstellen`}
      onclick={() => onrestore(version)}
    >
      <Icon name="rotate-ccw" size="sm" />Wiederherstellen
    </Button>
  {/if}
</Stack>
