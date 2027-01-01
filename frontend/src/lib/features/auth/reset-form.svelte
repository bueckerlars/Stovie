<script lang="ts">
  import { api } from '$lib/api';
  import { Alert } from '$lib/components/ui/alert';
  import { Button } from '$lib/components/ui/button';
  import { Form } from '$lib/components/ui/form';
  import { Stack } from '$lib/components/ui/stack';
  import { PasswordField } from '$lib/components/patterns';
  import { formAction } from '../form-action.svelte';
  import { resetSchema, validation } from './validation.svelte';

  let { token }: { token: string } = $props();

  let password = $state('');
  let done = $state(false);

  const fields = validation(resetSchema, () => ({ password }));

  const reset = formAction(async () => {
    await api.auth.reset({ reset_token: token, new_password: password });
    done = true;
  });
</script>

{#if done}
  <Stack gap={4}>
    <Alert tone="herb">Dein Passwort ist geändert. Du kannst dich jetzt anmelden.</Alert>
    <Button href="/login" class="h-13 text-body">Zur Anmeldung</Button>
  </Stack>
{:else if !token}
  <Alert>Dieser Link ist ungültig oder abgelaufen.</Alert>
{:else}
  <Form
    onsubmit={() => {
      if (fields.check()) void reset.submit();
    }}
  >
    <Stack gap={4}>
      {#if reset.error}<Alert>{reset.error}</Alert>{/if}
      <PasswordField
        label="Neues Passwort"
        id="new_password"
        bind:value={password}
        autocomplete="new-password"
        help="Mindestens 12 Zeichen."
        error={fields.errors.password}
      />
      <Button type="submit" disabled={reset.pending} class="h-13 text-body">Passwort ändern</Button>
    </Stack>
  </Form>
{/if}
