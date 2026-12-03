<script lang="ts">
  import { onMount } from 'svelte';
  import { api, errorMessage, type McpScope, type User } from '$lib/api';
  import { Alert } from '$lib/components/ui/alert';
  import { Button } from '$lib/components/ui/button';
  import { Stack } from '$lib/components/ui/stack';
  import { ResponsiveDialog } from '$lib/components/patterns';
  import McpScopePicker from './mcp-scope-picker.svelte';

  let { user, open = $bindable() }: { user: User; open: boolean } = $props();

  let scopes = $state<McpScope[]>([]);
  let loaded = $state(false);
  let error = $state('');

  onMount(async () => {
    try {
      scopes = (await api.admin.mcpCeiling(user.id)).scopes;
      loaded = true;
    } catch (e) {
      error = errorMessage(e);
    }
  });

  async function save() {
    error = '';
    try {
      await api.admin.setMcpCeiling(user.id, scopes);
      open = false;
    } catch (e) {
      error = errorMessage(e);
    }
  }
</script>

<ResponsiveDialog
  bind:open
  title={`MCP-Rechte von ${user.display_name}`}
  description="Obergrenze für alle Tokens dieser Person. Ohne Haken ist MCP für sie gesperrt."
>
  <Stack gap={4} class="px-6">
    {#if error}<Alert>{error}</Alert>{/if}
    {#if loaded}<McpScopePicker id={`ceiling-${user.id}`} bind:selected={scopes} />{/if}
  </Stack>
  {#snippet footer()}
    <Button variant="secondary" onclick={() => (open = false)}>Abbrechen</Button>
    <Button onclick={save} disabled={!loaded}>Speichern</Button>
  {/snippet}
</ResponsiveDialog>
