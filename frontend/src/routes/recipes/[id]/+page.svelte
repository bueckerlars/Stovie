<script lang="ts">
  import { page } from '$app/state';
  import { RecipeDetail } from '$lib/features/recipes';
</script>

{#key page.params.id}
  <RecipeDetail id={page.params.id ?? ''} />
{/key}
