<script lang="ts">
  import { page } from '$app/state';
  import { SharedRecipe } from '$lib/features/sharing';

  const servings = $derived(Number(page.url.searchParams.get('servings')) || undefined);
</script>

{#key page.params.slug}
  <SharedRecipe slug={page.params.slug ?? ''} {servings} />
{/key}
