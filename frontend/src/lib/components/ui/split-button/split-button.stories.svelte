<script module lang="ts">
  import { defineMeta } from '@storybook/addon-svelte-csf';
  import { DropdownMenuItem } from '../dropdown-menu';
  import { Icon } from '../icon';
  import SplitButton from './split-button.svelte';

  const { Story } = defineMeta({
    title: 'ui/SplitButton',
    component: SplitButton,
    tags: ['autodocs']
  });
</script>

<Story name="Default">
  {#snippet template()}
    <SplitButton href="/recipes/new" menuLabel="Weitere Möglichkeiten, ein Rezept anzulegen">
      <Icon name="plus" size="sm" />Neues Rezept
      {#snippet menu()}
        <DropdownMenuItem><Icon name="link" />Von Link importieren …</DropdownMenuItem>
      {/snippet}
    </SplitButton>
  {/snippet}
</Story>
