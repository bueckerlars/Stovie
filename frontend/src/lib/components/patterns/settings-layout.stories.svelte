<script module lang="ts">
  import { defineMeta } from '@storybook/addon-svelte-csf';
  import { Text } from '../ui/typography';
  import SettingsLayout from './settings-layout.svelte';
  import SettingsSection from './settings-section.svelte';

  const { Story } = defineMeta({
    title: 'patterns/SettingsLayout',
    component: SettingsLayout,
    tags: ['autodocs']
  });
</script>

{#snippet layout(open: boolean)}
  <SettingsLayout
    title="Einstellungen"
    href="/settings"
    profile={{ href: '/settings/profile', label: 'Profil', name: 'Lars' }}
    groups={[
      {
        items: [
          { href: '/settings/security', label: 'Sicherheit', icon: 'key-round', tone: 'neutral' }
        ]
      },
      {
        title: 'Rezepte',
        items: [
          { href: '/settings/import', label: 'Import', icon: 'smartphone', tone: 'herb' },
          { href: '/settings/export', label: 'Export', icon: 'download', tone: 'plum' }
        ]
      }
    ]}
    current="/settings/export"
    heading="Export"
    {open}
  >
    <SettingsSection description="Alle Rezepte in einer ZIP-Datei.">
      <Text>Inhalt</Text>
    </SettingsSection>
  </SettingsLayout>
{/snippet}

<!-- On phones "Liste" shows the list and "Bereich" the section, on desktop both show both. -->
<Story name="Liste">{#snippet template()}{@render layout(false)}{/snippet}</Story>
<Story name="Bereich">{#snippet template()}{@render layout(true)}{/snippet}</Story>
