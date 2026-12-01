<script lang="ts">
  import '$lib/styles/app.css';
  import { page } from '$app/state';
  import { ModeWatcher } from 'mode-watcher';
  import { AppShell } from '$lib/components/patterns';
  import {
    capabilities,
    features,
    isAuthPath,
    logout,
    navItems,
    session,
    Slot
  } from '$lib/features';

  let { data, children } = $props();

  $effect.pre(() => {
    capabilities.current = data.capabilities;
  });

  const nav = $derived(navItems(features, capabilities.current));
  const user = $derived(
    session.user
      ? {
          name: session.user.display_name,
          detail: session.user.role === 'admin' ? 'Admin' : 'Mitglied'
        }
      : undefined
  );
</script>

<svelte:head>
  <title>Stovie</title>
</svelte:head>

<ModeWatcher />

{#if isAuthPath(page.url.pathname)}
  {@render children()}
{:else}
  <AppShell {nav} {user} onlogout={() => logout()} currentPath={page.url.pathname}>
    {#snippet navExtra()}<Slot id="nav.primary" />{/snippet}
    {@render children()}
  </AppShell>
{/if}
