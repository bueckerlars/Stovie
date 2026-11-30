<script module lang="ts">
  import { defineMeta } from '@storybook/addon-svelte-csf';
  import Dropzone from './dropzone.svelte';

  const { Story } = defineMeta({ title: 'ui/Dropzone', component: Dropzone, tags: ['autodocs'] });
</script>

<Story name="Default" args={{ label: 'Bild hinzufügen oder hierher ziehen', onfiles: () => {} }} />
