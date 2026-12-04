import { defineFeature } from '../registry';
import ImportTextDialog from './import-text-dialog.svelte';
import TextMenuItem from './text-menu-item.svelte';

export default defineFeature({
  id: 'importing.text',
  requires: 'ai.import_text',
  routes: [],
  slots: {
    'collection.create': [{ label: 'Text einfügen', order: 11, component: TextMenuItem }],
    'collection.overlays': [{ label: 'Text-Import-Dialog', order: 11, component: ImportTextDialog }]
  }
});
