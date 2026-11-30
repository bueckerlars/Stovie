<script lang="ts">
  import { page } from '$app/state';
  import { AuthPage } from '$lib/components/patterns';
  import { ResetForm } from '$lib/features/auth';

  const token = $derived(page.url.searchParams.get('token') ?? '');
</script>

<svelte:head><title>Passwort zurücksetzen · Stovie</title></svelte:head>

<AuthPage title="Neues Passwort" description="Wähle ein neues Passwort für dein Konto.">
  <ResetForm {token} />
</AuthPage>
