<script module lang="ts">
  import { defineMeta } from '@storybook/addon-svelte-csf';
  import { Button } from '../button';
  import { Dialog, DialogContent, DialogDescription, DialogPart, DialogTitle } from './index';

  const { Story } = defineMeta({ title: 'ui/Dialog', component: DialogContent });
</script>

<Story name="Open">
  {#snippet template()}
    <Dialog open>
      <DialogContent>
        <DialogPart part="header">
          <DialogTitle>Frühere Fassungen</DialogTitle>
          <DialogDescription>
            Jedes Speichern legt eine Fassung an. Nichts geht verloren.
          </DialogDescription>
        </DialogPart>
        <DialogPart part="footer"><Button>Verstanden</Button></DialogPart>
      </DialogContent>
    </Dialog>
  {/snippet}
</Story>
