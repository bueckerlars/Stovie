<script lang="ts">
  import { goto } from '$app/navigation';
  import { page } from '$app/state';
  import { ApiError, api } from '$lib/api';
  import { CookView } from '$lib/features/recipes';

  const servings = $derived(Number(page.url.searchParams.get('servings')) || undefined);

  async function load(slug: string, want?: number) {
    try {
      return (await api.shares.view(slug, want)).recipe;
    } catch (e) {
      if (e instanceof ApiError && e.problem.code === 'login_required') {
        // eslint-disable-next-line svelte/no-navigation-without-resolve -- fixed internal path
        await goto(`/login?next=${encodeURIComponent(`/s/${slug}/cook${page.url.search}`)}`);
      }
      throw e;
    }
  }
</script>

{#key page.params.slug}
  {@const slug = page.params.slug ?? ''}
  <CookView
    load={(s) => load(slug, s)}
    backHref={`/s/${slug}${servings ? `?servings=${servings}` : ''}`}
    {servings}
  />
{/key}
