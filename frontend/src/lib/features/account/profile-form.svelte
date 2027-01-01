<script lang="ts">
  import { api } from '$lib/api';
  import { Alert } from '$lib/components/ui/alert';
  import { Button } from '$lib/components/ui/button';
  import { Form } from '$lib/components/ui/form';
  import { Input } from '$lib/components/ui/input';
  import { Stack } from '$lib/components/ui/stack';
  import { FormField, SettingsSection } from '$lib/components/patterns';
  import { formAction } from '../form-action.svelte';
  import { session } from '../session.svelte';
  import AvatarForm from './avatar-form.svelte';

  let displayName = $state(session.user?.display_name ?? '');
  let saved = $state(false);

  const save = formAction(async () => {
    session.user = await api.me.update(displayName);
    saved = true;
  });
</script>

<SettingsSection>
  <div class="mb-6"><AvatarForm /></div>
  <Form
    onsubmit={() => {
      saved = false;
      void save.submit();
    }}
  >
    <Stack gap={4} class="max-w-md">
      {#if save.error}<Alert>{save.error}</Alert>{/if}
      {#if saved}<Alert tone="herb">Gespeichert.</Alert>{/if}
      <FormField label="Name" id="profile_name">
        {#snippet children(props)}
          <Input {...props} bind:value={displayName} autocomplete="name" required />
        {/snippet}
      </FormField>
      <FormField
        label="E-Mail"
        id="profile_email"
        help="Die E-Mail-Adresse lässt sich nicht ändern."
      >
        {#snippet children(props)}
          <Input {...props} value={session.user?.email} readonly disabled />
        {/snippet}
      </FormField>
      <div><Button type="submit" disabled={save.pending}>Speichern</Button></div>
    </Stack>
  </Form>
</SettingsSection>
