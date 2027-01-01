<script lang="ts">
  import { goto } from '$app/navigation';
  import { resolve } from '$app/paths';
  import { api } from '$lib/api';
  import { Alert } from '$lib/components/ui/alert';
  import { Button } from '$lib/components/ui/button';
  import { Checkbox } from '$lib/components/ui/checkbox';
  import { Form } from '$lib/components/ui/form';
  import { Label } from '$lib/components/ui/label';
  import { Stack } from '$lib/components/ui/stack';
  import { formAction } from '../form-action.svelte';
  import { session } from '../session.svelte';
  import CredentialsFields from './credentials-fields.svelte';
  import { accountSchema, validation } from './validation.svelte';

  let { inviteToken, next = null }: { inviteToken?: string; next?: string | null } = $props();

  let displayName = $state('');
  let email = $state('');
  let password = $state('');
  let remember = $state(true);

  const fields = validation(accountSchema, () => ({ displayName, email, password }));

  const register = formAction(async () => {
    await api.auth.register({
      email,
      password,
      display_name: displayName,
      invite_token: inviteToken || undefined
    });
    session.user = await api.auth.login({ email, password, remember_me: remember });
    // eslint-disable-next-line svelte/no-navigation-without-resolve -- same-origin path, checked by safeNext
    await goto(next ?? resolve('/'));
  });
</script>

<Form
  onsubmit={() => {
    if (fields.check()) void register.submit();
  }}
>
  <Stack gap={4}>
    {#if register.error}<Alert>{register.error}</Alert>{/if}
    <CredentialsFields bind:displayName bind:email bind:password errors={fields.errors} />
    <Stack direction="row" align="center" gap={3} class="min-h-11">
      <Checkbox id="remember" bind:checked={remember} />
      <Label for="remember" class="font-normal">Auf diesem Gerät angemeldet bleiben</Label>
    </Stack>
    <Button type="submit" disabled={register.pending} class="h-13 text-body">Konto anlegen</Button>
  </Stack>
</Form>
