<script module lang="ts">
  import { defineMeta } from '@storybook/addon-svelte-csf';
  import { Dialog, DialogDescription, DialogPart, DialogTitle } from '../dialog';
  import SheetContent from './sheet-content.svelte';

  const { Story } = defineMeta({ title: 'ui/Sheet', component: SheetContent });
</script>

<Story name="Bottom">
  {#snippet template()}
    <Dialog open>
      <SheetContent side="bottom">
        <DialogPart part="header">
          <DialogTitle>Portionen</DialogTitle>
          <DialogDescription>Mengen werden umgerechnet.</DialogDescription>
        </DialogPart>
      </SheetContent>
    </Dialog>
  {/snippet}
</Story>
