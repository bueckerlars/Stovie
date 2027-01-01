<script lang="ts">
  import { Button } from '$lib/components/ui/button';
  import { Icon } from '$lib/components/ui/icon';
  import { Stack } from '$lib/components/ui/stack';
  import { SettingsSection } from '$lib/components/patterns';
  import { capabilities } from '../capabilities.svelte';
  import { logout, session } from '../session.svelte';
  import McpPanel from './mcp-panel.svelte';
  import PasskeysPanel from './passkeys-panel.svelte';
  import PasswordForm from './password-form.svelte';
  import ProfileForm from './profile-form.svelte';
</script>

<Stack gap={6}>
  <ProfileForm />
  <PasswordForm />
  {#if session.passkeys}<PasskeysPanel />{/if}
  {#if capabilities.current['mcp.server']}<McpPanel />{/if}
  <SettingsSection title="Abmelden">
    <Button variant="outline" onclick={() => logout()}>
      <Icon name="log-out" size="sm" />Abmelden
    </Button>
  </SettingsSection>
</Stack>
