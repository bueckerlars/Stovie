<script lang="ts">
  import {
    DropdownMenu,
    DropdownMenuContent,
    DropdownMenuGroup,
    DropdownMenuItem,
    DropdownMenuLabel,
    DropdownMenuRadioGroup,
    DropdownMenuRadioItem,
    DropdownMenuSeparator,
    DropdownMenuTrigger
  } from './index';
</script>

<DropdownMenu>
  <DropdownMenuTrigger>Menü</DropdownMenuTrigger>
  <DropdownMenuContent>
    <DropdownMenuGroup>
      <DropdownMenuLabel>Ansicht</DropdownMenuLabel>
      <DropdownMenuRadioGroup value="grid">
        <DropdownMenuRadioItem value="grid">Raster</DropdownMenuRadioItem>
        <DropdownMenuRadioItem value="list">Liste</DropdownMenuRadioItem>
      </DropdownMenuRadioGroup>
    </DropdownMenuGroup>
    <DropdownMenuSeparator />
    <DropdownMenuItem variant="destructive">Löschen</DropdownMenuItem>
  </DropdownMenuContent>
</DropdownMenu>
