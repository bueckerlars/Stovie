<script lang="ts">
  import { Container } from '$lib/components/ui/container';
  import { Stack } from '$lib/components/ui/stack';
  import { Tabs } from '$lib/components/ui/tabs';
  import { PageHeader } from '$lib/components/patterns';
  import { session, Slot } from '$lib/features';
  import { AuditPanel, HouseholdPanel, MyAccountPanel, SessionsPanel } from '$lib/features/account';

  const isAdmin = $derived(session.user?.role === 'admin');
  const items = $derived([
    ...(isAdmin ? [{ value: 'haushalt', label: 'Haushalt' }] : []),
    { value: 'konto', label: 'Mein Konto' },
    { value: 'sitzungen', label: 'Sitzungen' },
    ...(isAdmin ? [{ value: 'protokoll', label: 'Protokoll' }] : [])
  ]);
  let tab = $state(session.user?.role === 'admin' ? 'haushalt' : 'konto');
</script>

<svelte:head><title>Haushalt & Konto · Stovie</title></svelte:head>

<Container padded>
  <Stack gap={6}>
    <PageHeader title="Haushalt & Konto" description="Wer Zugriff auf eure Rezepte hat." />
    <Tabs bind:value={tab} {items} label="Bereiche">
      {#snippet panel(value)}
        {#if value === 'haushalt'}
          <HouseholdPanel />
        {:else if value === 'konto'}
          <MyAccountPanel />
        {:else if value === 'sitzungen'}
          <SessionsPanel />
        {:else}
          <AuditPanel />
        {/if}
      {/snippet}
    </Tabs>
    <Slot id="settings.sections" />
  </Stack>
</Container>
