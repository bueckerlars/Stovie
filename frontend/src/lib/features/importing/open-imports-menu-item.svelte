<script lang="ts">
  import { DropdownMenuItem } from '$lib/components/ui/dropdown-menu';
  import { Icon } from '$lib/components/ui/icon';
  import { openImportsDialog } from './import-state.svelte';
</script>

<DropdownMenuItem onSelect={() => (openImportsDialog.open = true)}>
  <Icon name="history" />Offene Importe …
</DropdownMenuItem>
