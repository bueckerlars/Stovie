import { Dialog as DialogPrimitive } from 'bits-ui';

export const Dialog = DialogPrimitive.Root;
export const DialogTrigger = DialogPrimitive.Trigger;
export const DialogClose = DialogPrimitive.Close;
export { default as DialogContent } from './dialog-content.svelte';
export { default as DialogPart } from './dialog-parts.svelte';
export { default as DialogTitle } from './dialog-title.svelte';
export { default as DialogDescription } from './dialog-description.svelte';
