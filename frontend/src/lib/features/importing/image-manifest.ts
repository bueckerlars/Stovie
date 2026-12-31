import { defineFeature } from '../registry';
import ImageMenuItem from './image-menu-item.svelte';
import ImportImageDialog from './import-image-dialog.svelte';

export default defineFeature({
  id: 'importing.image',
  requires: 'ai.import_image',
  routes: [],
  slots: {
    'collection.create': [{ label: 'Aus Foto', order: 12, component: ImageMenuItem }],
    'collection.overlays': [
      { label: 'Foto-Import-Dialog', order: 12, component: ImportImageDialog }
    ]
  }
});
