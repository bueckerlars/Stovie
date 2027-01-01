import { defineFeature } from '../registry';
import AiUsage from './ai-usage.svelte';
import ImportTextDialog from './import-text-dialog.svelte';
import TextMenuItem from './text-menu-item.svelte';

export default defineFeature({
  id: 'importing.ai',
  requires: 'ai.import_text',
  routes: [],
  settings: [
    {
      slug: 'ai',
      label: 'KI-Nutzung',
      icon: 'chef-hat',
      tone: 'primary',
      group: 'personal',
      order: 20,
      component: AiUsage
    }
  ],
  slots: {
    'collection.create': [{ label: 'Text einfügen', order: 11, component: TextMenuItem }],
    'collection.overlays': [{ label: 'Text-Import-Dialog', order: 11, component: ImportTextDialog }]
  }
});
