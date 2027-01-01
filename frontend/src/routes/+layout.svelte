<script lang="ts">
  import '$lib/styles/app.css';
  import { onMount } from 'svelte';
  import { onNavigate } from '$app/navigation';
  import { page } from '$app/state';
  import { ModeWatcher } from 'mode-watcher';
  import { AppShell } from '$lib/components/patterns';
  import {
    capabilities,
    features,
    isAuthPath,
    isSharePath,
    logout,
    navItems,
    session,
    Slot
  } from '$lib/features';
  import { recipeTransition } from '$lib/features/recipes';
  import { trackKeyboard } from '$lib/utils/keyboard';

  let { data, children } = $props();

  onNavigate(recipeTransition);
  onMount(trackKeyboard);

  $effect.pre(() => {
    capabilities.current = data.capabilities;
  });

  const nav = $derived(navItems(features, capabilities.current));
  const user = $derived(
    session.user
      ? {
          name: session.user.display_name,
          picture: session.user.avatar_thumb_url,
          detail: session.user.role === 'admin' ? 'Admin' : 'Mitglied'
        }
      : undefined
  );
</script>

<svelte:head>
  <title>Stovie</title>
</svelte:head>

<ModeWatcher />

<!-- Guests see a share link without the shell, members see it inside. -->
{#if isAuthPath(page.url.pathname) || (isSharePath(page.url.pathname) && !session.user)}
  {@render children()}
{:else}
  <AppShell {nav} {user} onlogout={() => logout()} currentPath={page.url.pathname}>
    {#snippet navExtra()}<Slot id="nav.primary" />{/snippet}
    {@render children()}
  </AppShell>
{/if}
