<script lang="ts">
  import { Button } from '$lib/components/ui/button';
  import { Icon } from '$lib/components/ui/icon';

  type Props = { favorite: boolean; onchange: (favorite: boolean) => void; class?: string };

  let { favorite, onchange, class: className }: Props = $props();
</script>

<Button
  variant="outline"
  size="icon"
  class={className}
  aria-pressed={favorite}
  aria-label={favorite ? 'Favorit entfernen' : 'Als Favorit markieren'}
  onclick={() => onchange(!favorite)}
>
  <Icon name="heart" class={favorite ? 'fill-current text-primary' : ''} />
</Button>
