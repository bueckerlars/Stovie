<script lang="ts">
  import { api, errorMessage } from '$lib/api';
  import { Alert } from '$lib/components/ui/alert';
  import { Avatar } from '$lib/components/ui/avatar';
  import { Button } from '$lib/components/ui/button';
  import { Stack } from '$lib/components/ui/stack';
  import { session } from '../session.svelte';
  import AvatarDialog from './avatar-dialog.svelte';

  let open = $state(false);
  let error = $state('');

  async function save(picture: Blob) {
    session.user = await api.me.setAvatar(picture);
  }

  async function remove() {
    error = '';
    try {
      session.user = await api.me.deleteAvatar();
    } catch (e) {
      error = errorMessage(e);
    }
  }
</script>

<Stack gap={3}>
  {#if error}<Alert>{error}</Alert>{/if}
  <Stack direction="row" gap={4} align="center" wrap>
    <Avatar size="lg" name={session.user?.display_name ?? ''} src={session.user?.avatar_url} />
    <Stack direction="row" gap={2} align="center">
      <Button variant="outline" size="sm" onclick={() => (open = true)}>Bild ändern</Button>
      {#if session.user?.avatar_url}
        <Button variant="ghost" size="sm" onclick={remove}>Entfernen</Button>
      {/if}
    </Stack>
  </Stack>
</Stack>

{#if open}
  <AvatarDialog bind:open {save} />
{/if}
