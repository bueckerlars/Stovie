<script lang="ts">
  import { DropdownMenuItem } from '../dropdown-menu';
  import SplitButton from './split-button.svelte';
</script>

<SplitButton href="/recipes/new" menuLabel="Weitere Möglichkeiten">
  Neues Rezept
  {#snippet menu()}<DropdownMenuItem>Von Link importieren …</DropdownMenuItem>{/snippet}
</SplitButton>
