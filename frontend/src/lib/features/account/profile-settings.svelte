<script lang="ts">
  import { Button } from '$lib/components/ui/button';
  import { Icon } from '$lib/components/ui/icon';
  import { Stack } from '$lib/components/ui/stack';
  import { logout } from '../session.svelte';
  import ProfileForm from './profile-form.svelte';
</script>

<Stack gap={6}>
  <ProfileForm />
  <div>
    <Button variant="outline" onclick={() => logout()}>
      <Icon name="log-out" size="sm" />Abmelden
    </Button>
  </div>
</Stack>
