<script module lang="ts">
  import { defineMeta } from '@storybook/addon-svelte-csf';
  import Textarea from './textarea.svelte';

  const { Story } = defineMeta({ title: 'ui/Textarea', component: Textarea, tags: ['autodocs'] });
</script>

<Story name="Default" args={{ placeholder: 'Schritt beschreiben', 'aria-label': 'Schritt' }} />
