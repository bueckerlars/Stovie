<script lang="ts">
  import { page } from '$app/state';
  import { Link } from '$lib/components/ui/link';
  import { AuthPage } from '$lib/components/patterns';
  import { RegisterForm } from '$lib/features/auth';

  const invite = $derived(page.url.searchParams.get('invite') ?? undefined);
</script>

<svelte:head><title>Konto anlegen · Stovie</title></svelte:head>

<AuthPage
  title="Willkommen bei Stovie"
  description={invite
    ? 'Du wurdest in einen Haushalt eingeladen. Leg dir ein Konto an.'
    : 'Leg dir ein Konto an.'}
>
  <RegisterForm inviteToken={invite} />
  {#snippet footer()}Schon ein Konto? <Link href="/login">Anmelden</Link>{/snippet}
</AuthPage>
