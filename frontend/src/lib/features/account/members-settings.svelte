<script lang="ts">
  import { Stack } from '$lib/components/ui/stack';
  import InvitesPanel from './invites-panel.svelte';
  import MembersPanel from './members-panel.svelte';
</script>

<Stack gap={6}>
  <MembersPanel />
  <InvitesPanel />
</Stack>
