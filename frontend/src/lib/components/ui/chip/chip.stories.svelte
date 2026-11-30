<script module lang="ts">
  import { defineMeta } from '@storybook/addon-svelte-csf';
  import { Icon } from '../icon';
  import Chip from './chip.svelte';

  const { Story } = defineMeta({ title: 'ui/Chip', component: Chip, tags: ['autodocs'] });
  let pressed = $state(false);
</script>

<Story name="Variants">
  {#snippet template()}
    <div class="flex flex-wrap gap-2">
      <Chip>Frühstück</Chip>
      <Chip variant="selected">Vegetarisch</Chip>
      <Chip variant="have"><Icon name="check" size="sm" />Hab ich da</Chip>
      <Chip variant="plum">Version 3</Chip>
      <Chip variant="butter"><Icon name="timer" size="sm" />6 Minuten</Chip>
    </div>
  {/snippet}
</Story>

<Story name="Toggle">
  {#snippet template()}
    <Chip {pressed} onclick={() => (pressed = !pressed)}>
      <Icon name="heart" size="sm" />Nur Favoriten
    </Chip>
  {/snippet}
</Story>
