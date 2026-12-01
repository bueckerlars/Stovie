<script module lang="ts">
  import { defineMeta } from '@storybook/addon-svelte-csf';
  import { EmptyState } from './index';
  import AppShell from './app-shell.svelte';

  const { Story } = defineMeta({
    title: 'patterns/AppShell',
    component: AppShell,
    parameters: { layout: 'fullscreen' }
  });
  const nav = [
    { label: 'Sammlung', icon: 'book-open', href: '/' },
    { label: 'Favoriten', icon: 'heart', href: '/favoriten' },
    { label: 'Neues Rezept', shortLabel: 'Neu', icon: 'plus', href: '/recipes/new' },
    {
      label: 'Haushalt & Konto',
      shortLabel: 'Konto',
      icon: 'users',
      href: '/haushalt',
      section: 'account'
    }
  ] as const;
</script>

<Story name="Sammlung (resize below 1024 px for the bottom nav)">
  {#snippet template()}
    <AppShell
      nav={[...nav]}
      currentPath="/"
      user={{ name: 'Lars', detail: 'Admin' }}
      onlogout={() => {}}
    >
      <div class="p-6">
        <EmptyState title="Noch keine Rezepte" description="Fang mit einem Lieblingsrezept an." />
      </div>
    </AppShell>
  {/snippet}
</Story>
