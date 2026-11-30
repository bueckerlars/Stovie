<script module lang="ts">
  import { defineMeta } from '@storybook/addon-svelte-csf';
  import { Button } from '../ui/button';
  import { Text } from '../ui/typography';
  import SettingsSection from './settings-section.svelte';

  const { Story } = defineMeta({
    title: 'patterns/SettingsSection',
    component: SettingsSection,
    tags: ['autodocs']
  });
</script>

<Story name="Mitglieder">
  {#snippet template()}
    <SettingsSection title="Mitglieder" description="Wer Zugriff auf eure Rezepte hat.">
      {#snippet actions()}<Button size="sm">Person einladen</Button>{/snippet}
      <Text>Lars (Admin), Jonas (Mitglied)</Text>
    </SettingsSection>
  {/snippet}
</Story>
