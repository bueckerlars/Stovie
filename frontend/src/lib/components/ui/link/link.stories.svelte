<script module lang="ts">
  import { defineMeta } from '@storybook/addon-svelte-csf';
  import Link from './link.svelte';

  const { Story } = defineMeta({ title: 'ui/Link', component: Link, tags: ['autodocs'] });
</script>

<Story name="Default">
  {#snippet template()}
    <Link href="/">Alle 54 anzeigen</Link>
  {/snippet}
</Story>
