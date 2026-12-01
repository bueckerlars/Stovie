<script lang="ts">
  import type { RecipeVersion } from '$lib/api';
  import { Badge } from '$lib/components/ui/badge';
  import { Button } from '$lib/components/ui/button';
  import { Icon } from '$lib/components/ui/icon';
  import { Stack } from '$lib/components/ui/stack';
  import { Text } from '$lib/components/ui/typography';
  import { formatDateTime } from '$lib/utils';

  type Props = { version: RecipeVersion; onselect: (version: RecipeVersion) => void };

  let { version, onselect }: Props = $props();
</script>

<li class="border-t border-border first:border-t-0">
  <!-- The current version has nothing to compare against, so only older ones are selectable. -->
  <Button
    variant="ghost"
    disabled={version.is_current}
    class="h-auto w-full justify-between py-3 text-left whitespace-normal disabled:opacity-100"
    aria-label={version.is_current
      ? undefined
      : `Fassung ${version.version_no} vom ${formatDateTime(version.created_at)} mit der aktuellen vergleichen`}
    onclick={() => onselect(version)}
  >
    <Stack gap={0} class="min-w-0 flex-1">
      <Stack direction="row" gap={2} align="center" wrap>
        <Badge variant="plum">v{version.version_no}</Badge>
        <Text as="span" variant="label">{formatDateTime(version.created_at)}</Text>
        {#if version.editor_name}
          <Text as="span" variant="sm" tone="muted">· {version.editor_name}</Text>
        {/if}
        {#if version.is_current}<Badge variant="herb">Aktuell</Badge>{/if}
      </Stack>
      {#if version.change_summary}
        <Text variant="sm" tone="muted">{version.change_summary}</Text>
      {/if}
    </Stack>
    {#if !version.is_current}<Icon
        name="chevron-right"
        size="sm"
        class="text-muted-foreground"
      />{/if}
  </Button>
</li>
