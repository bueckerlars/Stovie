<script lang="ts">
  import { DropdownMenuItem } from '$lib/components/ui/dropdown-menu';
  import { Icon } from '$lib/components/ui/icon';
  import { imageImportDialog } from './import-state.svelte';
</script>

<DropdownMenuItem onSelect={() => (imageImportDialog.open = true)}>
  <Icon name="image-plus" />Aus Foto oder Screenshot …
</DropdownMenuItem>
