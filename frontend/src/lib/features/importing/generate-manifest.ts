import { defineFeature } from '../registry';
import GenerateDialog from './generate-dialog.svelte';
import GenerateMenuItem from './generate-menu-item.svelte';

export default defineFeature({
  id: 'importing.generate',
  requires: 'ai.generate',
  routes: [],
  slots: {
    'collection.create': [{ label: 'Mit KI erfinden', order: 15, component: GenerateMenuItem }],
    'collection.overlays': [{ label: 'KI-Rezept-Dialog', order: 15, component: GenerateDialog }]
  }
});
