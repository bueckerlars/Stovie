<script module lang="ts">
  import { defineMeta } from '@storybook/addon-svelte-csf';
  import { Button } from '../button';
  import { Icon } from '../icon';
  import {
    DropdownMenu,
    DropdownMenuContent,
    DropdownMenuItem,
    DropdownMenuTrigger
  } from './index';

  const { Story } = defineMeta({ title: 'ui/DropdownMenu', tags: ['autodocs'] });
</script>

<Story name="Konto">
  {#snippet template()}
    <DropdownMenu>
      <DropdownMenuTrigger>
        {#snippet child({ props })}
          <Button variant="outline" {...props}>Lars</Button>
        {/snippet}
      </DropdownMenuTrigger>
      <DropdownMenuContent>
        <DropdownMenuItem><Icon name="users" />Haushalt &amp; Konto</DropdownMenuItem>
        <DropdownMenuItem><Icon name="log-out" />Abmelden</DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  {/snippet}
</Story>
