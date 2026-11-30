<script module lang="ts">
  import { defineMeta } from '@storybook/addon-svelte-csf';
  import Alert from './alert.svelte';

  const { Story } = defineMeta({ title: 'ui/Alert', component: Alert, tags: ['autodocs'] });
</script>

<Story name="Tones">
  {#snippet template()}
    <div class="flex max-w-md flex-col gap-3">
      <Alert>E-Mail oder Passwort falsch</Alert>
      <Alert tone="herb">Passwort geändert.</Alert>
      <Alert tone="butter">Der Link wird nur einmal angezeigt.</Alert>
    </div>
  {/snippet}
</Story>
