<script module lang="ts">
  import { defineMeta } from '@storybook/addon-svelte-csf';
  import { Icon } from '../icon';
  import Button from './button.svelte';

  const { Story } = defineMeta({ title: 'ui/Button', component: Button, tags: ['autodocs'] });
  const variants = ['primary', 'secondary', 'outline', 'ghost', 'plum', 'destructive'] as const;
</script>

<Story name="Variants">
  {#snippet template()}
    <div class="flex flex-wrap items-center gap-3">
      {#each variants as variant (variant)}
        <Button {variant}>{variant}</Button>
      {/each}
    </div>
  {/snippet}
</Story>

<Story name="Sizes and icons">
  {#snippet template()}
    <div class="flex flex-wrap items-center gap-3">
      <Button><Icon name="plus" size="sm" />Neues Rezept</Button>
      <Button size="sm" variant="outline">Klein</Button>
      <Button size="icon" variant="ghost" aria-label="Favorit"><Icon name="heart" /></Button>
      <Button disabled>Deaktiviert</Button>
      <Button href="/">Als Link</Button>
    </div>
  {/snippet}
</Story>
