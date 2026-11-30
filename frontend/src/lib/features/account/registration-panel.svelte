<script lang="ts">
  import { onMount } from 'svelte';
  import { api, errorMessage, type RegistrationMode } from '$lib/api';
  import { Alert } from '$lib/components/ui/alert';
  import { RadioGroup, RadioOption } from '$lib/components/ui/radio-group';
  import { SettingsSection } from '$lib/components/patterns';

  let mode = $state<RegistrationMode>('invite');
  let loaded = $state(false);
  let error = $state('');

  onMount(async () => {
    try {
      mode = (await api.admin.settings()).registration_mode;
      loaded = true;
    } catch (e) {
      error = errorMessage(e);
    }
  });

  async function change(next: string) {
    if (!loaded || next === mode) return;
    const previous = mode;
    mode = next as RegistrationMode;
    error = '';
    try {
      mode = (await api.admin.updateSettings(mode)).registration_mode;
    } catch (e) {
      mode = previous;
      error = errorMessage(e);
    }
  }
</script>

<SettingsSection title="Registrierung">
  {#if error}<Alert class="mb-3">{error}</Alert>{/if}
  <RadioGroup value={mode} onValueChange={change} aria-label="Registrierung" disabled={!loaded}>
    <RadioOption value="invite" label="Nur mit Einladung" description="Empfohlen für Haushalte" />
    <RadioOption value="open" label="Offen" description="Jeder mit Zugriff auf die Adresse" />
    <RadioOption value="closed" label="Geschlossen" description="Keine neuen Konten" />
  </RadioGroup>
</SettingsSection>
