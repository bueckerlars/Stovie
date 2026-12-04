import { defineFeature } from '../registry';
import ImageMenuItem from './image-menu-item.svelte';
import ImportImageDialog from './import-image-dialog.svelte';
import ImportTextDialog from './import-text-dialog.svelte';
import TextMenuItem from './text-menu-item.svelte';

export default defineFeature({
  id: 'importing.ai',
  requires: 'ai.import_text',
  routes: [],
  slots: {
    'collection.create': [
      { label: 'Text einfügen', order: 11, component: TextMenuItem },
      { label: 'Aus Foto', order: 12, component: ImageMenuItem }
    ],
    'collection.overlays': [
      { label: 'Text-Import-Dialog', order: 11, component: ImportTextDialog },
      { label: 'Foto-Import-Dialog', order: 12, component: ImportImageDialog }
    ]
  }
});
