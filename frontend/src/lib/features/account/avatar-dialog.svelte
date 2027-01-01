<script lang="ts">
  import { Alert } from '$lib/components/ui/alert';
  import { Button } from '$lib/components/ui/button';
  import { Dropzone } from '$lib/components/ui/dropzone';
  import { FileButton } from '$lib/components/ui/file-button';
  import { ImageCropper, type Selection } from '$lib/components/ui/image-cropper';
  import { Stack } from '$lib/components/ui/stack';
  import { ResponsiveDialog } from '$lib/components/patterns';
  import { formAction } from '../form-action.svelte';

  /** Edge of the uploaded square, as large as the server keeps it. */
  const OUTPUT = 512;

  type Props = { open: boolean; save: (picture: Blob) => Promise<void> };

  let { open = $bindable(), save }: Props = $props();

  /** The picked picture; without one, the dialog asks for it. */
  let url = $state('');
  $effect(() => {
    const picked = url;
    return () => URL.revokeObjectURL(picked);
  });

  let unreadable = $state(false);
  // Here and not in the cropper: turning a phone mounts it anew.
  let zoom = $state(1);
  let x = $state(0);
  let y = $state(0);

  function pick(file: File) {
    unreadable = false;
    [zoom, x, y] = [1, 0, 0];
    url = URL.createObjectURL(file);
  }

  /** Back to the first step, to pick another one. */
  function refuse() {
    unreadable = true;
    url = '';
  }

  let selection = $state<Selection | null>(null);

  const action = formAction(async () => {
    const { image, x, y, side } = selection!;
    const canvas = document.createElement('canvas');
    canvas.width = canvas.height = Math.min(OUTPUT, Math.round(side));
    const context = canvas.getContext('2d')!;
    context.imageSmoothingQuality = 'high'; // one step from a large photo looks jagged otherwise
    context.fillStyle = '#fff'; // transparency would turn black in JPEG
    context.fillRect(0, 0, canvas.width, canvas.height);
    const size = canvas.width;
    context.drawImage(image, x - side / 2, y - side / 2, side, side, 0, 0, size, size);
    const picture = await new Promise<Blob>((resolve, reject) =>
      canvas.toBlob((blob) => (blob ? resolve(blob) : reject(new Error())), 'image/jpeg', 0.9)
    );
    await save(picture);
    open = false;
  });
</script>

<ResponsiveDialog bind:open title={url ? 'Bild zuschneiden' : 'Profilbild ändern'}>
  <Stack gap={4} align="center" class="px-6">
    {#if action.error}<Alert>{action.error}</Alert>{/if}
    {#if url}
      <ImageCropper src={url} bind:selection bind:zoom bind:x bind:y onunreadable={refuse} />
    {:else}
      {#if unreadable}
        <Alert>Dieses Bild lässt sich nicht öffnen. Nimm JPEG, PNG oder WebP.</Alert>
      {/if}
      <Dropzone
        label="Bild hierher ziehen oder klicken"
        onfiles={([file]) => pick(file)}
        class="min-h-40 self-stretch"
      />
      <FileButton label="Bilddatei" onfile={pick}>Bild hochladen</FileButton>
    {/if}
  </Stack>
  {#snippet footer()}
    <Button variant="secondary" onclick={() => (open = false)}>Abbrechen</Button>
    {#if url}
      <Button onclick={action.submit} disabled={!selection || action.pending}>Speichern</Button>
    {/if}
  {/snippet}
</ResponsiveDialog>
