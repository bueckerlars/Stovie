<script lang="ts">
  import { AuthPage } from '$lib/components/patterns';
  import { SetupForm } from '$lib/features/auth';
</script>

<svelte:head><title>Einrichtung · Stovie</title></svelte:head>

<AuthPage
  title="Admin-Konto anlegen"
  description="Willkommen bei Stovie. Das erste Konto verwaltet den Haushalt."
>
  <SetupForm />
</AuthPage>
