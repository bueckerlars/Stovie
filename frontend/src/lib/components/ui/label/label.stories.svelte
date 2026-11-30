<script module lang="ts">
  import { defineMeta } from '@storybook/addon-svelte-csf';
  import { Input } from '../input';
  import Label from './label.svelte';

  const { Story } = defineMeta({ title: 'ui/Label', component: Label, tags: ['autodocs'] });
</script>

<Story name="With input">
  {#snippet template()}
    <div class="flex max-w-sm flex-col gap-1.5">
      <Label for="portionen">Portionen</Label>
      <Input id="portionen" value="4" />
    </div>
  {/snippet}
</Story>
