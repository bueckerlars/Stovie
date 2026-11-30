<script lang="ts">
  import { Link } from '$lib/components/ui/link';
  import { AuthPage } from '$lib/components/patterns';
  import { session } from '$lib/features';
  import { LoginForm } from '$lib/features/auth';
</script>

<svelte:head><title>Anmelden · Stovie</title></svelte:head>

<AuthPage title="Anmelden" description="Schön, dass du da bist.">
  <LoginForm />
  {#snippet footer()}
    {#if session.registrationMode === 'open'}
      Noch kein Konto? <Link href="/register">Konto anlegen</Link>
    {/if}
  {/snippet}
</AuthPage>
