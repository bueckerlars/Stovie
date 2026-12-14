<script lang="ts">
  import type { ImportJobDetail } from '$lib/api';
  import { Card, CardSection } from '$lib/components/ui/card';
  import { Stack } from '$lib/components/ui/stack';
  import { Heading } from '$lib/components/ui/typography';
  import SourceList from './source-list.svelte';

  /** Slot `recipe.form.aside`: the original beside the imported draft. */
  type Props = { job?: ImportJobDetail | null };

  let { job }: Props = $props();
</script>

{#if job?.sources.length}
  <Card>
    <CardSection>
      <Stack gap={3}>
        <Heading variant="h3">Original</Heading>
        <SourceList sources={job.sources} />
      </Stack>
    </CardSection>
  </Card>
{/if}
