<script lang="ts">
  import { DropdownMenuItem } from '$lib/components/ui/dropdown-menu';
  import { Icon } from '$lib/components/ui/icon';
  import { generateDialog } from './import-state.svelte';
</script>

<DropdownMenuItem onSelect={() => (generateDialog.open = true)}>
  <Icon name="chef-hat" />Mit KI erfinden …
</DropdownMenuItem>
