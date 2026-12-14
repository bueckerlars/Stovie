<script lang="ts">
  import { DropdownMenuItem } from '$lib/components/ui/dropdown-menu';
  import { Icon } from '$lib/components/ui/icon';
  import { pdfImportDialog } from './import-state.svelte';
</script>

<DropdownMenuItem onSelect={() => (pdfImportDialog.open = true)}>
  <Icon name="file-text" />Aus PDF …
</DropdownMenuItem>
