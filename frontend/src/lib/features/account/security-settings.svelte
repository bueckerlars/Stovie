<script lang="ts">
  import { Stack } from '$lib/components/ui/stack';
  import { session } from '../session.svelte';
  import PasskeysPanel from './passkeys-panel.svelte';
  import PasswordForm from './password-form.svelte';
  import SessionsPanel from './sessions-panel.svelte';
</script>

<Stack gap={6}>
  <PasswordForm />
  {#if session.passkeys}<PasskeysPanel />{/if}
  <SessionsPanel />
</Stack>
