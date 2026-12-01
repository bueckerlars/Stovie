<script lang="ts">
  import { page } from '$app/state';
  import { api } from '$lib/api';
  import { CookView } from '$lib/features/recipes';

  const servings = $derived(Number(page.url.searchParams.get('servings')) || undefined);
</script>

{#key page.params.id}
  {@const id = page.params.id ?? ''}
  <CookView load={(s) => api.recipes.get(id, s)} backHref={`/recipes/${id}`} {servings} />
{/key}
