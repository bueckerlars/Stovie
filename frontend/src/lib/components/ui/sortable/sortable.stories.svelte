<script module lang="ts">
  import { defineMeta } from '@storybook/addon-svelte-csf';
  import Sortable from './sortable.svelte';

  const { Story } = defineMeta({
    title: 'ui/Sortable',
    component: Sortable as never,
    tags: ['autodocs']
  });
  const items = ['Mehl', 'Eier', 'Milch', 'Salz'];
</script>

<Story name="Default">
  {#snippet template()}
    <Sortable {items} key={(item: string) => item} itemLabel="Zutat" onmove={() => {}}>
      {#snippet row(item: string)}<div class="flex h-11 items-center">{item}</div>{/snippet}
    </Sortable>
  {/snippet}
</Story>
