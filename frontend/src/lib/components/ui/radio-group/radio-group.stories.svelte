<script module lang="ts">
  import { defineMeta } from '@storybook/addon-svelte-csf';
  import RadioGroup from './radio-group.svelte';
  import RadioOption from './radio-option.svelte';

  const { Story } = defineMeta({
    title: 'ui/RadioGroup',
    component: RadioGroup,
    tags: ['autodocs']
  });
</script>

<Story name="Cards">
  {#snippet template()}
    <RadioGroup value="invite" aria-label="Registrierung" class="max-w-xl">
      <RadioOption value="invite" label="Nur mit Einladung" description="Empfohlen für Haushalte" />
      <RadioOption value="open" label="Offen" description="Jeder mit Zugriff auf die Adresse" />
      <RadioOption value="closed" label="Geschlossen" description="Keine neuen Konten" />
    </RadioGroup>
  {/snippet}
</Story>
