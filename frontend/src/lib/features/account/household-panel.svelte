<script lang="ts">
  import { Grid } from '$lib/components/ui/grid';
  import { Stack } from '$lib/components/ui/stack';
  import InvitesPanel from './invites-panel.svelte';
  import MembersPanel from './members-panel.svelte';
  import RegistrationPanel from './registration-panel.svelte';
</script>

<Stack gap={6}>
  <MembersPanel />
  <Grid min="lg" gap={6} class="items-start lg:grid-cols-2">
    <InvitesPanel />
    <RegistrationPanel />
  </Grid>
</Stack>
