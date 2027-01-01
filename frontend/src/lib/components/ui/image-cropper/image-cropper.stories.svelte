<script module lang="ts">
  import { defineMeta } from '@storybook/addon-svelte-csf';
  import ImageCropper from './image-cropper.svelte';

  const { Story } = defineMeta({
    title: 'ui/ImageCropper',
    component: ImageCropper,
    tags: ['autodocs']
  });

  const src =
    'data:image/svg+xml,<svg xmlns="http://www.w3.org/2000/svg" width="900" height="500"><circle cx="450" cy="250" r="200" fill="orange"/></svg>';
</script>

<Story name="Default" args={{ src, onunreadable: () => {} }} />
