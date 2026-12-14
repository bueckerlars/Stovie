<script lang="ts">
  import { page } from '$app/state';
  import { ImportProgress } from '$lib/features/importing';
  import { RecipeForm } from '$lib/features/recipes';

  const importId = $derived(page.url.searchParams.get('import'));
</script>

{#if importId}
  {#key importId}
    <ImportProgress id={importId}>
      {#snippet ready(job)}<RecipeForm mode="create" importJob={job} />{/snippet}
    </ImportProgress>
  {/key}
{:else}
  <RecipeForm mode="create" />
{/if}
