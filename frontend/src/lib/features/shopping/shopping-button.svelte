<script lang="ts">
  import type { Recipe } from '$lib/api';
  import { Button } from '$lib/components/ui/button';
  import { Icon } from '$lib/components/ui/icon';
  import { displayLines } from '$lib/utils/display';
  import ShoppingDialog from './shopping-dialog.svelte';

  type Props = { recipe: Recipe };

  let { recipe }: Props = $props();

  let open = $state(false);
  const lines = $derived(displayLines(recipe));
</script>

<Button
  variant="outline"
  size="icon"
  class="size-10 rounded-full"
  aria-label="Auf Einkaufsliste"
  title="Auf Einkaufsliste"
  disabled={lines.length === 0}
  onclick={() => (open = true)}
>
  <Icon name="shopping-basket" />
</Button>

<ShoppingDialog bind:open {lines} />
