<script module lang="ts">
  import { defineMeta } from '@storybook/addon-svelte-csf';
  import ConfirmDialog from './confirm-dialog.svelte';

  const { Story } = defineMeta({ title: 'patterns/ConfirmDialog', component: ConfirmDialog });
</script>

<Story
  name="Destructive"
  args={{
    open: true,
    title: 'Rezept löschen?',
    description: 'Shakshuka mit Feta und alle früheren Fassungen werden gelöscht.',
    confirmLabel: 'Rezept löschen',
    destructive: true,
    onconfirm: () => {}
  }}
/>
