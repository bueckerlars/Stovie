<script lang="ts">
  import { page } from '$app/state';
  import { CookView } from '$lib/features/recipes';

  const servings = $derived(Number(page.url.searchParams.get('servings')) || undefined);
</script>

{#key page.params.id}
  <CookView id={page.params.id ?? ''} {servings} />
{/key}
