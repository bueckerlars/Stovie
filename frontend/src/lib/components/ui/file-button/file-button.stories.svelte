<script module lang="ts">
  import { defineMeta } from '@storybook/addon-svelte-csf';
  import FileButton from './file-button.svelte';

  const { Story } = defineMeta({
    title: 'ui/FileButton',
    component: FileButton,
    tags: ['autodocs']
  });
</script>

<Story name="Default">
  {#snippet template()}
    <FileButton label="Bilddatei" variant="outline" onfile={() => {}}>Bild wählen</FileButton>
  {/snippet}
</Story>
