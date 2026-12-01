<script lang="ts">
  import { DropdownMenuItem } from '$lib/components/ui/dropdown-menu';
  import { Icon } from '$lib/components/ui/icon';
  import { importDialog } from './import-state.svelte';
</script>

<DropdownMenuItem onSelect={() => (importDialog.open = true)}>
  <Icon name="link" />Von Link importieren …
</DropdownMenuItem>
