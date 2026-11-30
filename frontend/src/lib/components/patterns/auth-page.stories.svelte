<script module lang="ts">
  import { defineMeta } from '@storybook/addon-svelte-csf';
  import AuthPage from './auth-page.svelte';

  const { Story } = defineMeta({
    title: 'patterns/AuthPage',
    component: AuthPage,
    tags: ['autodocs'],
    parameters: { layout: 'fullscreen' }
  });
</script>

<Story name="Default">
  {#snippet template()}
    <AuthPage title="Willkommen bei Stovie" description="Leg dir ein Konto an.">
      <p class="text-center">Formular</p>
      {#snippet footer()}Schon ein Konto? Anmelden{/snippet}
    </AuthPage>
  {/snippet}
</Story>
