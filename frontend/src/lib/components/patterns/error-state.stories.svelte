<script module lang="ts">
  import { defineMeta } from '@storybook/addon-svelte-csf';
  import ErrorState from './error-state.svelte';

  const { Story } = defineMeta({
    title: 'patterns/ErrorState',
    component: ErrorState,
    tags: ['autodocs']
  });
</script>

<Story
  name="With retry"
  args={{
    message: 'Der Server hat nicht geantwortet. Versuch es gleich nochmal.',
    onretry: () => {}
  }}
/>
