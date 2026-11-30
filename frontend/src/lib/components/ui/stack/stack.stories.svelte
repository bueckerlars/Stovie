<script module lang="ts">
  import { defineMeta } from '@storybook/addon-svelte-csf';
  import { Badge } from '../badge';
  import Stack from './stack.svelte';

  const { Story } = defineMeta({ title: 'ui/Stack', component: Stack, tags: ['autodocs'] });
</script>

<Story name="Row and column">
  {#snippet template()}
    <Stack gap={4}>
      <Stack direction="row" gap={2}><Badge>1</Badge><Badge>2</Badge><Badge>3</Badge></Stack>
      <Stack direction="row" gap={2} justify="between">
        <Badge>links</Badge><Badge>rechts</Badge>
      </Stack>
    </Stack>
  {/snippet}
</Story>
