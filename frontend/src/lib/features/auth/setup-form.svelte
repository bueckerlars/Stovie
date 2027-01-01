<script lang="ts">
  import { goto } from '$app/navigation';
  import { resolve } from '$app/paths';
  import { api } from '$lib/api';
  import { Alert } from '$lib/components/ui/alert';
  import { Button } from '$lib/components/ui/button';
  import { Form } from '$lib/components/ui/form';
  import { Stack } from '$lib/components/ui/stack';
  import { formAction } from '../form-action.svelte';
  import { loadSession, session } from '../session.svelte';
  import CredentialsFields from './credentials-fields.svelte';
  import { accountSchema, validation } from './validation.svelte';

  let displayName = $state('');
  let email = $state('');
  let password = $state('');

  const fields = validation(accountSchema, () => ({ displayName, email, password }));

  const setup = formAction(async () => {
    await api.auth.setup({ email, password, display_name: displayName });
    session.user = await api.auth.login({ email, password, remember_me: true });
    await loadSession(true);
    await goto(resolve('/'));
  });
</script>

<Form
  onsubmit={() => {
    if (fields.check()) void setup.submit();
  }}
>
  <Stack gap={4}>
    {#if setup.error}<Alert>{setup.error}</Alert>{/if}
    <CredentialsFields bind:displayName bind:email bind:password errors={fields.errors} />
    <Button type="submit" disabled={setup.pending} class="h-13 text-body">
      Admin-Konto anlegen
    </Button>
  </Stack>
</Form>
