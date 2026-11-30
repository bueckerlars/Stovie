<script lang="ts">
  import { api } from '$lib/api';
  import { Alert } from '$lib/components/ui/alert';
  import { Button } from '$lib/components/ui/button';
  import { Form } from '$lib/components/ui/form';
  import { Stack } from '$lib/components/ui/stack';
  import { PasswordField, SettingsSection } from '$lib/components/patterns';
  import { formAction } from '../form-action.svelte';

  let current = $state('');
  let next = $state('');
  let saved = $state(false);

  const change = formAction(async () => {
    await api.me.changePassword({ current_password: current, new_password: next });
    current = next = '';
    saved = true;
  });
</script>

<SettingsSection title="Passwort ändern" description="Andere Geräte werden dabei abgemeldet.">
  <Form
    onsubmit={() => {
      saved = false;
      void change.submit();
    }}
  >
    <Stack gap={4} class="max-w-md">
      {#if change.error}<Alert>{change.error}</Alert>{/if}
      {#if saved}<Alert tone="herb">Passwort geändert.</Alert>{/if}
      <PasswordField
        label="Aktuelles Passwort"
        id="current_password"
        bind:value={current}
        autocomplete="current-password"
      />
      <PasswordField
        label="Neues Passwort"
        id="new_password"
        bind:value={next}
        autocomplete="new-password"
        help="Mindestens 12 Zeichen."
      />
      <div><Button type="submit" disabled={change.pending}>Passwort ändern</Button></div>
    </Stack>
  </Form>
</SettingsSection>
