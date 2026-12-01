<script lang="ts">
  import type { Recipe } from '$lib/api';
  import ShareDialog from './share-dialog.svelte';
  import { shareDialog } from './share-state.svelte';

  let { recipe }: { recipe: Pick<Recipe, 'id' | 'title'> } = $props();

  // The state is module wide: never carry an open dialog over to the next recipe page.
  $effect(() => () => (shareDialog.open = false));
</script>

<ShareDialog bind:open={shareDialog.open} recipeId={recipe.id} recipeTitle={recipe.title} />
