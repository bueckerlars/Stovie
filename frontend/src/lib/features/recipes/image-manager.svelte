<script lang="ts">
  import type { ImageItem } from './form-model';
  import { Button } from '$lib/components/ui/button';
  import { Dropzone } from '$lib/components/ui/dropzone';
  import { Icon } from '$lib/components/ui/icon';
  import { Image } from '$lib/components/ui/image';
  import { Sortable } from '$lib/components/ui/sortable';
  import { Stack } from '$lib/components/ui/stack';
  import { Text } from '$lib/components/ui/typography';

  type Props = {
    images: ImageItem[];
    busy?: boolean;
    onadd: (files: File[]) => void;
    onremove: (id: string) => void;
    onmove: (from: number, to: number) => void;
  };

  let { images, busy = false, onadd, onremove, onmove }: Props = $props();
</script>

<Stack gap={3}>
  {#if images.length > 0}
    <Sortable items={images} key={(image) => image.id} itemLabel="Bild" {onmove}>
      {#snippet row(image, index)}
        <Stack direction="row" gap={3} align="center">
          <Image src={image.url} alt="" class="aspect-[4/3] w-24 shrink-0 rounded-md" />
          <Text variant="sm" tone="muted" class="flex-1">
            {index === 0 ? 'Titelbild' : `Bild ${index + 1}`}
          </Text>
          <Button
            variant="ghost"
            size="icon"
            aria-label={`Bild ${index + 1} entfernen`}
            onclick={() => onremove(image.id)}
          >
            <Icon name="trash" />
          </Button>
        </Stack>
      {/snippet}
    </Sortable>
  {/if}
  <Dropzone label="Bild hinzufügen oder hierher ziehen" multiple disabled={busy} onfiles={onadd} />
</Stack>
