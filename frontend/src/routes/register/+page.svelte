<script lang="ts">
  import { page } from '$app/state';
  import { Link } from '$lib/components/ui/link';
  import { AuthPage } from '$lib/components/patterns';
  import { RegisterForm } from '$lib/features/auth';
  import { safeNext } from '$lib/utils/next';

  const invite = $derived(page.url.searchParams.get('invite') ?? undefined);
  const next = $derived(safeNext(page.url.searchParams.get('next')));
  const loginHref = $derived(next ? `/login?next=${encodeURIComponent(next)}` : '/login');
</script>

<svelte:head><title>Konto anlegen · Stovie</title></svelte:head>

<AuthPage
  title="Willkommen bei Stovie"
  description={invite
    ? 'Du wurdest in einen Haushalt eingeladen. Leg dir ein Konto an.'
    : 'Leg dir ein Konto an.'}
>
  <RegisterForm inviteToken={invite} {next} />
  {#snippet footer()}Schon ein Konto? <Link href={loginHref}>Anmelden</Link>{/snippet}
</AuthPage>
