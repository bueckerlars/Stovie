<script lang="ts">
  import { page } from '$app/state';
  import { RecipeForm } from '$lib/features/recipes';
</script>

{#key page.params.id}
  <RecipeForm mode="edit" id={page.params.id ?? ''} />
{/key}
