<script lang="ts">
  import { DropdownMenuItem } from '$lib/components/ui/dropdown-menu';
  import { Icon } from '$lib/components/ui/icon';
  import { textImportDialog } from './import-state.svelte';
</script>

<DropdownMenuItem onSelect={() => (textImportDialog.open = true)}>
  <Icon name="file-text" />Text einfügen …
</DropdownMenuItem>
