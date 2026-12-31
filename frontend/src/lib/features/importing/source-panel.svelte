<script lang="ts">
  import type { ImportJobDetail, RecipeInput } from '$lib/api';
  import { Card, CardSection } from '$lib/components/ui/card';
  import { Stack } from '$lib/components/ui/stack';
  import { Heading } from '$lib/components/ui/typography';
  import RequestPanel from './request-panel.svelte';
  import SourceList from './source-list.svelte';

  /** Slot `recipe.form.aside`: the original beside the imported draft, or what was asked for. */
  type Props = {
    job?: ImportJobDetail | null;
    draft?: () => RecipeInput;
    onreplace?: (id: string, refined: boolean) => void;
  };

  let { job, draft, onreplace }: Props = $props();
</script>

{#if job?.request}
  <Card>
    <CardSection>
      <Stack gap={3}><RequestPanel {job} request={job.request} {draft} {onreplace} /></Stack>
    </CardSection>
  </Card>
{:else if job?.sources.length}
  <Card>
    <CardSection>
      <Stack gap={3}>
        <Heading variant="h3">Original</Heading>
        <SourceList sources={job.sources} />
      </Stack>
    </CardSection>
  </Card>
{/if}
