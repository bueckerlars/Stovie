<script module lang="ts">
  import { defineMeta } from '@storybook/addon-svelte-csf';
  import { Button } from '../button';
  import { Icon } from '../icon';
  import {
    DropdownMenu,
    DropdownMenuCheckboxItem,
    DropdownMenuContent,
    DropdownMenuGroup,
    DropdownMenuItem,
    DropdownMenuLabel,
    DropdownMenuRadioGroup,
    DropdownMenuRadioItem,
    DropdownMenuSeparator,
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

<Story name="Mit Auswahl und Löschen">
  {#snippet template()}
    <DropdownMenu>
      <DropdownMenuTrigger>
        {#snippet child({ props })}
          <Button variant="outline" {...props}>Mehr</Button>
        {/snippet}
      </DropdownMenuTrigger>
      <DropdownMenuContent>
        <DropdownMenuGroup>
          <DropdownMenuLabel>Sortieren</DropdownMenuLabel>
          <DropdownMenuRadioGroup value="a">
            <DropdownMenuRadioItem value="a">A–Z</DropdownMenuRadioItem>
            <DropdownMenuRadioItem value="b">Zuletzt hinzugefügt</DropdownMenuRadioItem>
          </DropdownMenuRadioGroup>
        </DropdownMenuGroup>
        <DropdownMenuSeparator />
        <DropdownMenuCheckboxItem checked>vegan</DropdownMenuCheckboxItem>
        <DropdownMenuSeparator />
        <DropdownMenuItem variant="destructive"><Icon name="trash" />Löschen</DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  {/snippet}
</Story>
