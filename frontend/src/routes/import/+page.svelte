<script lang="ts">
  import { page } from '$app/state';
  import { CaptureLanding } from '$lib/features/importing';
</script>

<svelte:head><title>Rezept importieren · Stovie</title></svelte:head>

<CaptureLanding query={page.url.searchParams} />
