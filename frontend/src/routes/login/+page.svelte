<script lang="ts">
  import { page } from '$app/state';
  import { Link } from '$lib/components/ui/link';
  import { AuthPage } from '$lib/components/patterns';
  import { session } from '$lib/features';
  import { LoginForm } from '$lib/features/auth';
  import { safeNext } from '$lib/utils/next';

  const next = $derived(safeNext(page.url.searchParams.get('next')));
  const query = $derived(next ? `?next=${encodeURIComponent(next)}` : '');
</script>

<svelte:head><title>Anmelden · Stovie</title></svelte:head>

<AuthPage title="Anmelden" description="Schön, dass du da bist.">
  <LoginForm {next} />
  {#snippet footer()}
    {#if session.registrationMode === 'open'}
      Noch kein Konto? <Link href={`/register${query}`}>Konto anlegen</Link>
    {/if}
  {/snippet}
</AuthPage>
