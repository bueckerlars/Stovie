<script lang="ts">
  import { api } from '$lib/api';
  import { Button } from '$lib/components/ui/button';
  import { Icon } from '$lib/components/ui/icon';
  import { SettingsSection } from '$lib/components/patterns';
</script>

<SettingsSection
  title="Export"
  description="Alle Rezepte als JSON-LD, mit Bildern, in einer ZIP-Datei. Das ist auch dein Backup."
>
  <Button variant="outline" href={api.exporting.all()} download>
    <Icon name="download" size="sm" />Alle Rezepte exportieren (ZIP)
  </Button>
</SettingsSection>
