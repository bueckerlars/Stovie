<script lang="ts">
  import { Button } from '../ui/button';
  import {
    Dialog,
    DialogContent,
    DialogDescription,
    DialogPart,
    DialogTitle,
    DialogClose
  } from '../ui/dialog';

  type Props = {
    open: boolean;
    title: string;
    description?: string;
    confirmLabel: string;
    cancelLabel?: string;
    /** Destructive actions use the destructive button and need a concrete verb as label. */
    destructive?: boolean;
    onconfirm: () => void;
  };

  let {
    open = $bindable(false),
    title,
    description,
    confirmLabel,
    cancelLabel = 'Abbrechen',
    destructive = false,
    onconfirm
  }: Props = $props();
</script>

<Dialog bind:open>
  <DialogContent>
    <DialogPart part="header">
      <DialogTitle>{title}</DialogTitle>
      {#if description}<DialogDescription>{description}</DialogDescription>{/if}
    </DialogPart>
    <DialogPart part="footer">
      <DialogClose>
        {#snippet child({ props })}
          <Button {...props} variant="secondary">{cancelLabel}</Button>
        {/snippet}
      </DialogClose>
      <Button
        variant={destructive ? 'destructive' : 'primary'}
        onclick={() => {
          onconfirm();
          open = false;
        }}
      >
        {confirmLabel}
      </Button>
    </DialogPart>
  </DialogContent>
</Dialog>
