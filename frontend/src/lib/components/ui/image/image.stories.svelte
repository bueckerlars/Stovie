<script module lang="ts">
  import { defineMeta } from '@storybook/addon-svelte-csf';
  import Image from './image.svelte';

  const { Story } = defineMeta({ title: 'ui/Image', component: Image, tags: ['autodocs'] });
</script>

<Story name="Placeholder (no photo)" args={{ alt: 'Shakshuka mit Feta', src: null }} />
