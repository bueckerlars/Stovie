<script lang="ts">
  import type { Recipe } from '$lib/api';
  import { Button } from '$lib/components/ui/button';
  import { Icon } from '$lib/components/ui/icon';
  import ShareDialog from './share-dialog.svelte';

  // The recipe detail page hands every `recipe.detail.actions` contribution the loaded recipe.
  let { recipe }: { recipe: Pick<Recipe, 'id' | 'title'> } = $props();

  let open = $state(false);
</script>

<Button variant="outline" onclick={() => (open = true)}>
  <Icon name="share-2" size="sm" />Teilen
</Button>
<ShareDialog bind:open recipeId={recipe.id} recipeTitle={recipe.title} />
