<script lang="ts">
  import { setMode, userPrefersMode } from 'mode-watcher';
  import { RadioGroup, RadioOption } from '$lib/components/ui/radio-group';
  import { SettingsSection } from '$lib/components/patterns';
</script>

<SettingsSection description="Die Auswahl gilt nur auf diesem Gerät.">
  <RadioGroup
    value={userPrefersMode.current}
    onValueChange={(mode) => setMode(mode as 'system' | 'light' | 'dark')}
    aria-label="Darstellung"
  >
    <RadioOption value="system" label="System" description="Wie auf deinem Gerät eingestellt" />
    <RadioOption value="light" label="Hell" />
    <RadioOption value="dark" label="Dunkel" />
  </RadioGroup>
</SettingsSection>
