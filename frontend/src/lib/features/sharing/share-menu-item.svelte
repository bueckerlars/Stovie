<script lang="ts">
  import { DropdownMenuItem } from '$lib/components/ui/dropdown-menu';
  import { Icon } from '$lib/components/ui/icon';
  import { shareDialog } from './share-state.svelte';
</script>

<DropdownMenuItem onSelect={() => (shareDialog.open = true)}>
  <Icon name="link" class="text-muted-foreground" />Link teilen …
</DropdownMenuItem>
