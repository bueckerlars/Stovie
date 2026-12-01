<script lang="ts">
  import { goto } from '$app/navigation';
  import { resolve } from '$app/paths';
  import { api } from '$lib/api';
  import { Alert } from '$lib/components/ui/alert';
  import { Button } from '$lib/components/ui/button';
  import { Checkbox } from '$lib/components/ui/checkbox';
  import { Form } from '$lib/components/ui/form';
  import { Input } from '$lib/components/ui/input';
  import { Label } from '$lib/components/ui/label';
  import { Stack } from '$lib/components/ui/stack';
  import { FormField, PasswordField } from '$lib/components/patterns';
  import { formAction } from '../form-action.svelte';
  import { session } from '../session.svelte';

  /** Already sanitised by the route (`safeNext`). */
  let { next = null }: { next?: string | null } = $props();

  let email = $state('');
  let password = $state('');
  let remember = $state(false);

  const login = formAction(async () => {
    session.user = await api.auth.login({ email, password, remember_me: remember });
    // eslint-disable-next-line svelte/no-navigation-without-resolve -- same-origin path, checked by safeNext
    await goto(next ?? resolve('/'));
  });
</script>

<Form onsubmit={login.submit}>
  <Stack gap={4}>
    {#if login.error}<Alert>{login.error}</Alert>{/if}
    <FormField label="E-Mail" id="email">
      {#snippet children(props)}
        <Input
          {...props}
          name="email"
          type="email"
          bind:value={email}
          autocomplete="username"
          required
        />
      {/snippet}
    </FormField>
    <PasswordField id="password" bind:value={password} autocomplete="current-password" />
    <Stack direction="row" align="center" gap={3} class="min-h-11">
      <Checkbox id="remember" bind:checked={remember} />
      <Label for="remember" class="font-normal">Angemeldet bleiben</Label>
    </Stack>
    <Button type="submit" disabled={login.pending} class="h-13 text-body">Anmelden</Button>
  </Stack>
</Form>
